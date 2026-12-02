import ipaddress

import pytest

from quietv import cli, scan


class RecordingSigner:
    def __init__(self):
        self.signed = []

    def Sign(self, data):
        self.signed.append(data)
        return b"signature"

    def GetPublicKey(self):
        return "public key"


def test_sign_only_never_hands_out_the_public_key():
    inner = RecordingSigner()
    signer = scan.SignOnly(inner)
    assert signer.Sign(b"token") == b"signature"
    assert inner.signed == [b"token"]
    with pytest.raises(scan.NotTrusted):
        signer.GetPublicKey()


def test_parse_network_accepts_hosts_and_limits_the_size():
    assert scan.parse_network("192.168.1.77/24") == ipaddress.IPv4Network("192.168.1.0/24")
    with pytest.raises(scan.ScanError):
        scan.parse_network("10.0.0.0/16")
    with pytest.raises(scan.ScanError):
        scan.parse_network("not a network")


@pytest.mark.parametrize(
    ("output", "name"),
    [
        ("Amazon\nAFTKRT\n", "Amazon AFTKRT"),
        ("Changhong\nAI PONT\n", "Changhong AI PONT"),
        ("Sony\nSony BRAVIA 4K VH21\n", "Sony BRAVIA 4K VH21"),
        ("\nAFTKRT\n", "AFTKRT"),
        ("", ""),
    ],
)
def test_device_name(output, name):
    assert scan.device_name(output) == name


def test_scan_checks_every_host_and_identifies_open_ones_in_order():
    network = ipaddress.IPv4Network("192.168.1.0/28")
    checked = []

    def check(host, port):
        checked.append(host)
        return host in ("192.168.1.10", "192.168.1.2")

    found = scan.scan(network, 5555, check, probe=lambda h, p: scan.Found(h, "TV", trusted=True))
    assert len(checked) == 14
    assert [f.host for f in found] == ["192.168.1.2", "192.168.1.10"]


def test_untrusted_tv_is_explained():
    assert "quietv probe" in scan.Found("192.168.1.5").describe()
    assert scan.Found("192.168.1.5", "Amazon AFTKRT", trusted=True).describe() == "Amazon AFTKRT"


def test_cli_prints_what_it_found(monkeypatch, capsys):
    monkeypatch.setattr(scan, "scan", lambda network, port: [scan.Found("192.168.1.30", "CHiQ AI PONT", True)])
    assert cli.main(["scan", "--subnet", "192.168.1.0/24"]) == 0
    out = capsys.readouterr().out
    assert "192.168.1.0/24" in out
    assert "192.168.1.30  CHiQ AI PONT" in out
    assert cli.main(["scan", "--subnet", "10.0.0.0/8"]) == 1
