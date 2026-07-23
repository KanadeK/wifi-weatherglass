"""Read-only adapters for the currently connected Wi-Fi interface."""

import platform
import re
import subprocess
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from statistics import fmean
from typing import Protocol

import psutil

from wifi_weatherglass.domain.models import ConnectionSample, SampleSource

_AIRPORT = Path(
    "/System/Library/PrivateFrameworks/Apple80211.framework/Versions/Current/Resources/airport"
)
_PING_TIME = re.compile(
    r"(?:time|时间)\s*[=<]\s*(\d+(?:\.\d+)?)\s*ms",
    flags=re.IGNORECASE,
)
_SAFE_TARGET = re.compile(r"^[A-Za-z0-9_.:]+$")


class SystemAdapterError(RuntimeError):
    """Raised when current-connection metrics cannot be collected."""


@dataclass(frozen=True, slots=True)
class CommandResult:
    """Sanitized result from one argument-array command."""

    args: tuple[str, ...]
    returncode: int
    stdout: str
    stderr: str


@dataclass(frozen=True, slots=True)
class CurrentConnection:
    """Raw current-interface fields before report pseudonymization."""

    interface_name: str
    network_id: str
    access_point_id: str
    signal_dbm: float
    channel: int | None


class CommandRunner(Protocol):
    """Injectable subprocess boundary."""

    def __call__(self, args: tuple[str, ...], timeout_seconds: float) -> CommandResult: ...


def _default_runner(
    args: tuple[str, ...],
    timeout_seconds: float,
) -> CommandResult:
    try:
        completed = subprocess.run(
            args,
            check=False,
            capture_output=True,
            text=True,
            errors="replace",
            timeout=timeout_seconds,
            shell=False,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        raise SystemAdapterError(f"command could not run: {args[0]}") from error
    return CommandResult(
        args=args,
        returncode=completed.returncode,
        stdout=completed.stdout,
        stderr=completed.stderr,
    )


def _fields(text: str) -> dict[str, str]:
    values: dict[str, str] = {}
    for line in text.splitlines():
        key, separator, value = line.partition(":")
        if separator:
            values[key.strip().casefold()] = value.strip()
    return values


def parse_windows_interface(text: str) -> CurrentConnection:
    """Parse `netsh wlan show interfaces` in supported English/Chinese locales."""

    values = _fields(text)
    state = values.get("state", values.get("状态", "")).casefold()
    if state and state not in {"connected", "已连接"}:
        raise SystemAdapterError("the wireless interface is not connected")

    try:
        interface = values.get("name", values.get("名称", ""))
        network = values["ssid"]
        access_point = values["bssid"]
        signal_text = values.get("signal", values.get("信号", ""))
        channel_text = values.get("channel", values.get("频道", ""))
        signal_percent = float(signal_text.rstrip("%"))
        channel = int(channel_text)
    except (KeyError, ValueError) as error:
        raise SystemAdapterError("current Windows Wi-Fi fields could not be parsed") from error
    if not interface or not network or not access_point:
        raise SystemAdapterError("current Windows Wi-Fi fields are incomplete")
    return CurrentConnection(
        interface_name=interface,
        network_id=network,
        access_point_id=access_point,
        signal_dbm=round(signal_percent / 2.0 - 100.0, 2),
        channel=channel,
    )


def _frequency_to_channel(frequency_mhz: int) -> int | None:
    if frequency_mhz == 2484:
        return 14
    if 2412 <= frequency_mhz <= 2472:
        return (frequency_mhz - 2407) // 5
    if 5000 <= frequency_mhz <= 5895:
        return (frequency_mhz - 5000) // 5
    if 5955 <= frequency_mhz <= 7115:
        return (frequency_mhz - 5950) // 5
    return None


def parse_linux_link(text: str, *, interface_name: str) -> CurrentConnection:
    """Parse `iw dev <interface> link`, which reports only the current link."""

    connected = re.search(r"(?im)^Connected to\s+([0-9a-f:]{17})", text)
    network = re.search(r"(?im)^\s*SSID:\s*(.+)$", text)
    signal = re.search(r"(?im)^\s*signal:\s*(-?\d+(?:\.\d+)?)\s*dBm", text)
    frequency = re.search(r"(?im)^\s*freq:\s*(\d+)", text)
    if not connected or not network or not signal:
        raise SystemAdapterError("current Linux Wi-Fi fields could not be parsed")
    return CurrentConnection(
        interface_name=interface_name,
        network_id=network.group(1).strip(),
        access_point_id=connected.group(1),
        signal_dbm=float(signal.group(1)),
        channel=(_frequency_to_channel(int(frequency.group(1))) if frequency else None),
    )


def parse_macos_airport(text: str, *, interface_name: str) -> CurrentConnection:
    """Parse the current connection returned by the macOS airport utility."""

    values = _fields(text)
    try:
        signal = float(values["agrctlrssi"])
        network = values["ssid"]
        access_point = values["bssid"]
        channel_match = re.match(r"\d+", values["channel"])
    except (KeyError, ValueError) as error:
        raise SystemAdapterError("current macOS Wi-Fi fields could not be parsed") from error
    return CurrentConnection(
        interface_name=interface_name,
        network_id=network,
        access_point_id=access_point,
        signal_dbm=signal,
        channel=int(channel_match.group()) if channel_match else None,
    )


def parse_ping(text: str, *, probes: int) -> tuple[float, float]:
    """Calculate latency and loss from reply lines, independent of summary locale."""

    replies: list[float] = []
    for line in text.splitlines():
        if "ttl" not in line.casefold():
            continue
        match = _PING_TIME.search(line)
        if match:
            replies.append(float(match.group(1)))
    if not replies:
        raise SystemAdapterError("ping returned no successful replies")
    if len(replies) > probes:
        replies = replies[:probes]
    loss = (probes - len(replies)) / probes * 100.0
    return round(fmean(replies), 2), round(loss, 2)


def _utc_now() -> datetime:
    return datetime.now(UTC)


class SystemAdapter:
    """Collect one real sample from the current link and one explicit probe target."""

    def __init__(
        self,
        *,
        platform_name: str | None = None,
        runner: CommandRunner = _default_runner,
    ) -> None:
        self._platform_name = platform_name or platform.system()
        self._runner = runner

    def _checked(self, args: tuple[str, ...], timeout_seconds: float = 5) -> str:
        result = self._runner(args, timeout_seconds)
        if result.returncode != 0:
            raise SystemAdapterError(f"command failed: {args[0]}")
        return result.stdout

    def _windows_connection(self) -> CurrentConnection:
        output = self._checked(("netsh", "wlan", "show", "interfaces"))
        return parse_windows_interface(output)

    def _linux_connection(self) -> CurrentConnection:
        device_output = self._checked(("iw", "dev"))
        match = re.search(r"(?im)^\s*Interface\s+(\S+)", device_output)
        if not match:
            raise SystemAdapterError("no Linux wireless interface was found")
        interface = match.group(1)
        link_output = self._checked(("iw", "dev", interface, "link"))
        return parse_linux_link(link_output, interface_name=interface)

    def _macos_connection(self) -> CurrentConnection:
        ports = self._checked(("networksetup", "-listallhardwareports"))
        interface_match = re.search(
            r"(?im)^Hardware Port:\s*(?:Wi-Fi|AirPort)\s*$"
            r"\s*^Device:\s*(\S+)",
            ports,
        )
        if not interface_match or not _AIRPORT.is_file():
            raise SystemAdapterError("the macOS current-link utility is unavailable")
        output = self._checked((str(_AIRPORT), "-I"))
        return parse_macos_airport(
            output,
            interface_name=interface_match.group(1),
        )

    def _connection(self) -> CurrentConnection:
        if self._platform_name == "Windows":
            return self._windows_connection()
        if self._platform_name == "Linux":
            return self._linux_connection()
        if self._platform_name == "Darwin":
            return self._macos_connection()
        raise SystemAdapterError(f"unsupported platform: {self._platform_name}")

    def _ensure_interface_up(self, interface_name: str) -> None:
        matching = [
            stats
            for name, stats in psutil.net_if_stats().items()
            if name.casefold() == interface_name.casefold()
        ]
        if not matching:
            raise SystemAdapterError("the current Wi-Fi interface is not visible to psutil")
        if not matching[0].isup:
            raise SystemAdapterError("the current Wi-Fi interface is down")

    def _ping_args(self, target: str, probes: int) -> tuple[str, ...]:
        if self._platform_name == "Windows":
            return ("ping", "-n", str(probes), "-w", "2000", target)
        return ("ping", "-c", str(probes), "-W", "2", target)

    def collect_sample(
        self,
        *,
        probe_target: str,
        probes: int = 4,
        now: Callable[[], datetime] = _utc_now,
        require_interface_up: bool = True,
    ) -> ConnectionSample:
        """Collect a current-link sample without scanning neighboring devices."""

        if not 1 <= probes <= 20:
            raise SystemAdapterError("probe count must be between 1 and 20")
        if not _SAFE_TARGET.fullmatch(probe_target) or probe_target.startswith("-"):
            raise SystemAdapterError("probe target contains unsupported characters")

        connection = self._connection()
        if require_interface_up:
            self._ensure_interface_up(connection.interface_name)
        ping_output = self._checked(
            self._ping_args(probe_target, probes),
            timeout_seconds=probes * 3,
        )
        latency, loss = parse_ping(ping_output, probes=probes)
        return ConnectionSample(
            timestamp=now(),
            signal_dbm=connection.signal_dbm,
            latency_ms=latency,
            packet_loss_pct=loss,
            channel_utilization_pct=None,
            channel=connection.channel,
            network_id=connection.network_id,
            access_point_id=connection.access_point_id,
            interface_name=connection.interface_name,
            source=SampleSource.SYSTEM,
        )
