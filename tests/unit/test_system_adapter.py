from datetime import UTC, datetime

import pytest

from wifi_weatherglass.adapters.system_adapter import (
    CommandResult,
    SystemAdapter,
    SystemAdapterError,
    parse_linux_link,
    parse_macos_airport,
    parse_ping,
    parse_windows_interface,
)
from wifi_weatherglass.domain.models import SampleSource

WINDOWS_OUTPUT = """
    Name                   : Wi-Fi
    State                  : connected
    SSID                   : Home Lab
    BSSID                  : AA:BB:CC:DD:EE:FF
    Radio type             : 802.11ax
    Channel                : 36
    Signal                 : 82%
"""

WINDOWS_CHINESE_OUTPUT = """
    名称                   : WLAN
    状态                   : 已连接
    SSID                   : 合成网络
    BSSID                  : 11:22:33:44:55:66
    频道                   : 149
    信号                   : 74%
"""

LINUX_OUTPUT = """
Connected to aa:bb:cc:dd:ee:ff (on wlan0)
    SSID: Home Lab
    freq: 5180
    RX: 315219 bytes
    signal: -53 dBm
"""

MACOS_OUTPUT = """
     agrCtlRSSI: -57
     state: running
     op mode: station
     SSID: Home Lab
     BSSID: aa:bb:cc:dd:ee:ff
     channel: 44
"""

PING_OUTPUT = """
Reply from 192.0.2.1: bytes=32 time=12ms TTL=64
Reply from 192.0.2.1: bytes=32 time=18ms TTL=64
Request timed out.
Reply from 192.0.2.1: bytes=32 time<1ms TTL=64
Packets: Sent = 4, Received = 3, Lost = 1 (25% loss),
Minimum = 0ms, Maximum = 18ms, Average = 10ms
"""


def test_parse_windows_current_interface_in_english_and_chinese() -> None:
    english = parse_windows_interface(WINDOWS_OUTPUT)
    chinese = parse_windows_interface(WINDOWS_CHINESE_OUTPUT)

    assert english.interface_name == "Wi-Fi"
    assert english.signal_dbm == -59
    assert english.channel == 36
    assert chinese.interface_name == "WLAN"
    assert chinese.signal_dbm == -63
    assert chinese.channel == 149


def test_parse_linux_and_macos_current_connection() -> None:
    linux = parse_linux_link(LINUX_OUTPUT, interface_name="wlan0")
    macos = parse_macos_airport(MACOS_OUTPUT, interface_name="en0")

    assert linux.signal_dbm == -53
    assert linux.channel == 36
    assert macos.signal_dbm == -57
    assert macos.channel == 44


def test_ping_parser_uses_reply_lines_not_summary_values() -> None:
    latency, loss = parse_ping(PING_OUTPUT, probes=4)

    assert latency == pytest.approx(10.33, abs=0.01)
    assert loss == 25


def test_ping_parser_rejects_total_failure() -> None:
    with pytest.raises(SystemAdapterError, match="no successful"):
        parse_ping("Request timed out.", probes=4)


def test_system_adapter_builds_real_sample_with_injected_runner() -> None:
    calls: list[tuple[str, ...]] = []

    def runner(args: tuple[str, ...], timeout_seconds: float) -> CommandResult:
        calls.append(args)
        assert timeout_seconds > 0
        if args[0] == "netsh":
            return CommandResult(args=args, returncode=0, stdout=WINDOWS_OUTPUT, stderr="")
        return CommandResult(args=args, returncode=0, stdout=PING_OUTPUT, stderr="")

    adapter = SystemAdapter(platform_name="Windows", runner=runner)
    sample = adapter.collect_sample(
        probe_target="192.0.2.1",
        probes=4,
        now=lambda: datetime(2026, 1, 15, 8, 0, tzinfo=UTC),
        require_interface_up=False,
    )

    assert sample.source is SampleSource.SYSTEM
    assert sample.signal_dbm == -59
    assert sample.latency_ms == pytest.approx(10.33, abs=0.01)
    assert sample.packet_loss_pct == 25
    assert sample.channel_utilization_pct is None
    assert calls == [
        ("netsh", "wlan", "show", "interfaces"),
        ("ping", "-n", "4", "-w", "2000", "192.0.2.1"),
    ]


def test_system_adapter_rejects_unsupported_platform() -> None:
    adapter = SystemAdapter(platform_name="Plan9")

    with pytest.raises(SystemAdapterError, match="unsupported"):
        adapter.collect_sample(
            probe_target="192.0.2.1",
            probes=1,
            require_interface_up=False,
        )


def test_windows_parser_rejects_disconnected_interface() -> None:
    with pytest.raises(SystemAdapterError, match="not connected"):
        parse_windows_interface("State : disconnected\nSSID : Private")


def test_linux_adapter_reads_current_link_without_scan() -> None:
    calls: list[tuple[str, ...]] = []

    def runner(args: tuple[str, ...], timeout_seconds: float) -> CommandResult:
        calls.append(args)
        if args == ("iw", "dev"):
            return CommandResult(
                args=args,
                returncode=0,
                stdout="phy#0\n\tInterface wlan0\n",
                stderr="",
            )
        if args[:2] == ("iw", "dev"):
            return CommandResult(args=args, returncode=0, stdout=LINUX_OUTPUT, stderr="")
        return CommandResult(args=args, returncode=0, stdout=PING_OUTPUT, stderr="")

    sample = SystemAdapter(platform_name="Linux", runner=runner).collect_sample(
        probe_target="192.0.2.1",
        probes=4,
        now=lambda: datetime(2026, 1, 15, 8, 0, tzinfo=UTC),
        require_interface_up=False,
    )

    assert sample.interface_name == "wlan0"
    assert sample.channel == 36
    assert calls[0:2] == [("iw", "dev"), ("iw", "dev", "wlan0", "link")]
    assert all("scan" not in call for args in calls for call in args)


def test_system_adapter_rejects_unsafe_target_and_probe_count() -> None:
    adapter = SystemAdapter(platform_name="Windows")

    with pytest.raises(SystemAdapterError, match="probe target"):
        adapter.collect_sample(
            probe_target="-n",
            probes=4,
            require_interface_up=False,
        )
    with pytest.raises(SystemAdapterError, match="probe count"):
        adapter.collect_sample(
            probe_target="192.0.2.1",
            probes=0,
            require_interface_up=False,
        )


def test_command_failure_does_not_echo_stderr() -> None:
    private_error = "SSID=PrivateNetwork token=secret-value"

    def runner(args: tuple[str, ...], timeout_seconds: float) -> CommandResult:
        return CommandResult(
            args=args,
            returncode=1,
            stdout="",
            stderr=private_error,
        )

    adapter = SystemAdapter(platform_name="Windows", runner=runner)

    with pytest.raises(SystemAdapterError) as error:
        adapter.collect_sample(
            probe_target="192.0.2.1",
            probes=1,
            require_interface_up=False,
        )

    assert private_error not in str(error.value)
