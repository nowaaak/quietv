import pytest

from quietv import cli, dns

VALIDATED = (
    "lp{{InterfaceName: wlan0 UsePrivateDns: true PrivateDnsServerName: dns.adguard-dns.com "
    "ValidatedPrivateDnsAddresses: [94.140.15.15,94.140.14.14] Domains: null}}\n"
)
NOT_VALIDATED = VALIDATED.replace("94.140.15.15,94.140.14.14", "")


def test_presets_and_host_names():
    assert dns.resolve_target("adguard") == "dns.adguard-dns.com"
    assert dns.resolve_target("DNS4EU") == "noads.joindns4.eu"
    assert dns.resolve_target("Dns.Example.org") == "dns.example.org"


@pytest.mark.parametrize("target", ["mullvad", "1.1.1.1", "x;reboot.com", "https://dns.example.org", "a b.org", ""])
def test_anything_but_a_host_name_is_refused(target):
    with pytest.raises(dns.DnsError):
        dns.resolve_target(target)


def test_state_treats_null_as_default(fake_tv):
    tv = fake_tv(
        {"settings get global private_dns_mode": "null\n", "settings get global private_dns_specifier": "null\n"}
    )
    assert dns.state(tv) == dns.DnsState("", "")
    assert "default" in dns.state(tv).describe()


def test_validated_needs_addresses_for_the_same_host(fake_tv):
    assert dns.validated(fake_tv({"dumpsys connectivity": VALIDATED}), "dns.adguard-dns.com")
    assert not dns.validated(fake_tv({"dumpsys connectivity": NOT_VALIDATED}), "dns.adguard-dns.com")
    assert not dns.validated(fake_tv({"dumpsys connectivity": VALIDATED}), "noads.joindns4.eu")


def test_use_host_switches_and_returns_the_previous_state(fake_tv):
    tv = fake_tv({"settings get global private_dns_mode": "opportunistic\n", "dumpsys connectivity": VALIDATED})
    previous = dns.use_host(tv, "dns.adguard-dns.com", sleep=lambda _: None)
    assert previous == dns.DnsState("opportunistic", "")
    assert "settings put global private_dns_specifier dns.adguard-dns.com" in tv.commands
    assert "settings put global private_dns_mode hostname" in tv.commands


def test_use_host_puts_the_old_setting_back_when_the_tv_cannot_reach_it(fake_tv):
    tv = fake_tv({"settings get global private_dns_mode": "null\n", "dumpsys connectivity": NOT_VALIDATED})
    with pytest.raises(dns.DnsError, match="port 853"):
        dns.use_host(tv, "dns.adguard-dns.com", wait=3, sleep=lambda _: None)
    assert tv.commands[-2:] == [
        "settings delete global private_dns_specifier",
        "settings delete global private_dns_mode",
    ]
    assert sum(c == "dumpsys connectivity" for c in tv.commands) == 3


def test_reset_deletes_both_settings(fake_tv):
    tv = fake_tv({"settings get global private_dns_mode": "hostname\n"})
    dns.reset(tv)
    assert "settings delete global private_dns_mode" in tv.commands
    assert "settings delete global private_dns_specifier" in tv.commands


def test_cli_set_and_argument_checks(monkeypatch, fake_tv, capsys):
    tv = fake_tv({"dumpsys connectivity": VALIDATED})
    monkeypatch.setattr(cli, "connect", lambda args: tv)
    assert cli.main(["dns", "set", "adguard"]) == 0
    assert "dns.adguard-dns.com" in capsys.readouterr().out
    with pytest.raises(SystemExit):
        cli.main(["dns", "set"])
    with pytest.raises(SystemExit):
        cli.main(["dns", "status", "adguard"])
    assert cli.main(["dns", "set", "x;reboot"]) == 1
    assert not any("reboot" in c for c in tv.commands)
