from wifi_weatherglass.domain.privacy import pseudonymize, redact_text, sanitize_sample


def test_pseudonymization_is_stable_per_salt_and_changes_across_salts() -> None:
    first = pseudonymize("Private SSID", salt="alpha", prefix="network")
    again = pseudonymize("Private SSID", salt="alpha", prefix="network")
    other = pseudonymize("Private SSID", salt="beta", prefix="network")

    assert first == again
    assert first != other
    assert "Private" not in first


def test_sanitize_sample_masks_network_and_access_point(stable_samples) -> None:
    sanitized = sanitize_sample(stable_samples[0], salt="report")

    assert sanitized.network_id.startswith("network-")
    assert sanitized.access_point_id.startswith("ap-")
    assert "SyntheticLab" not in sanitized.model_dump_json()


def test_redaction_removes_credentials_mac_and_ip() -> None:
    text = (
        "token=ghp_examplevalue password: correct-horse bssid=AA:BB:CC:DD:EE:FF gateway=192.168.1.1"
    )

    redacted = redact_text(text)

    assert "examplevalue" not in redacted
    assert "correct-horse" not in redacted
    assert "AA:BB:CC:DD:EE:FF" not in redacted
    assert "192.168.1.1" not in redacted
