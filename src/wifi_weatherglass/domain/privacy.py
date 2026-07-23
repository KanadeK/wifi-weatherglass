"""Identifier pseudonymization and report text redaction."""

import re
from hashlib import sha256

from wifi_weatherglass.domain.models import ConnectionSample

_CREDENTIAL_PATTERN = re.compile(r"(?i)\b(token|api[_-]?key|password|secret)\s*[:=]\s*([^\s,;]+)")
_BEARER_PATTERN = re.compile(r"(?i)\b(authorization\s*:\s*bearer)\s+([^\s,;]+)")
_MAC_PATTERN = re.compile(r"(?i)\b(?:[0-9a-f]{2}[:-]){5}[0-9a-f]{2}\b")
_IPV4_PATTERN = re.compile(
    r"\b(?:25[0-5]|2[0-4]\d|1?\d?\d)"
    r"(?:\.(?:25[0-5]|2[0-4]\d|1?\d?\d)){3}\b"
)
_NETWORK_PSEUDONYM = re.compile(r"^network-[0-9a-f]{12}$")
_ACCESS_POINT_PSEUDONYM = re.compile(r"^ap-[0-9a-f]{12}$")


def pseudonymize(value: str, *, salt: str, prefix: str) -> str:
    """Create a stable, non-reversible short label."""

    digest = sha256(f"{salt}\0{value}".encode()).hexdigest()[:12]
    return f"{prefix}-{digest}"


def sanitize_sample(sample: ConnectionSample, *, salt: str) -> ConnectionSample:
    """Return a copy with network and access-point identifiers masked."""

    network = (
        sample.network_id
        if _NETWORK_PSEUDONYM.fullmatch(sample.network_id)
        else pseudonymize(sample.network_id, salt=salt, prefix="network")
    )
    access_point = (
        sample.access_point_id
        if _ACCESS_POINT_PSEUDONYM.fullmatch(sample.access_point_id)
        else pseudonymize(sample.access_point_id, salt=salt, prefix="ap")
    )
    return sample.model_copy(update={"network_id": network, "access_point_id": access_point})


def redact_text(text: str) -> str:
    """Redact common credential, MAC, and IPv4 shapes from exported text."""

    redacted = _CREDENTIAL_PATTERN.sub(lambda match: f"{match.group(1)}=[redacted]", text)
    redacted = _BEARER_PATTERN.sub(lambda match: f"{match.group(1)} [redacted]", redacted)
    redacted = _MAC_PATTERN.sub("[redacted-mac]", redacted)
    return _IPV4_PATTERN.sub("[redacted-ip]", redacted)
