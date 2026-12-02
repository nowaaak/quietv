import ipaddress
import socket
from collections.abc import Callable, Iterable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass

from quietv.tv import DEFAULT_PORT, _adb_errors, _signer

MAX_ADDRESSES = 1024
PORT_TIMEOUT = 0.5
ADB_TIMEOUT = 4.0
WORKERS = 64


class ScanError(Exception):
    pass


class NotTrusted(Exception):
    pass


class SignOnly:
    def __init__(self, signer):
        self._signer = signer

    def Sign(self, data):
        return self._signer.Sign(data)

    def GetPublicKey(self):
        raise NotTrusted()


@dataclass(frozen=True)
class Found:
    host: str
    name: str = ""
    trusted: bool = False

    def describe(self) -> str:
        if self.trusted:
            return self.name or "Android device"
        return "ADB is open, but this TV has not accepted quietv yet. Run quietv probe to allow it."


def parse_network(text: str) -> ipaddress.IPv4Network:
    try:
        network = ipaddress.IPv4Network(text, strict=False)
    except ValueError as e:
        raise ScanError(f"not an IPv4 network: {text!r}") from e
    if network.num_addresses > MAX_ADDRESSES:
        raise ScanError(f"{network} has {network.num_addresses} addresses, scan at most {MAX_ADDRESSES} at once")
    return network


def local_network() -> ipaddress.IPv4Network:
    probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        probe.connect(("192.0.2.1", 9))
        address = probe.getsockname()[0]
    except OSError as e:
        raise ScanError("cannot tell this computer's network. Pass it with --subnet, for example 192.168.1.0/24") from e
    finally:
        probe.close()
    if address.startswith("127."):
        raise ScanError("this computer has no network address. Pass the network with --subnet")
    return ipaddress.IPv4Network(f"{address}/24", strict=False)


def port_open(host: str, port: int, timeout: float = PORT_TIMEOUT) -> bool:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def open_hosts(
    hosts: Iterable[str],
    port: int = DEFAULT_PORT,
    check: Callable[[str, int], bool] = port_open,
) -> list[str]:
    hosts = list(hosts)
    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        results = list(pool.map(lambda h: check(h, port), hosts))
    return [h for h, ok in zip(hosts, results, strict=True) if ok]


def device_name(output: str) -> str:
    lines = [line.strip() for line in output.splitlines() if line.strip()]
    if not lines:
        return ""
    if len(lines) == 1:
        return lines[0]
    maker, model = lines[0], lines[1]
    return model if model.lower().startswith(maker.lower()) else f"{maker} {model}"


def identify(host: str, port: int = DEFAULT_PORT, timeout: float = ADB_TIMEOUT) -> Found:
    from adb_shell.adb_device import AdbDeviceTcp
    from adb_shell.exceptions import AdbConnectionError, DeviceAuthError

    device = AdbDeviceTcp(host, port, default_transport_timeout_s=timeout)
    try:
        device.connect(rsa_keys=[SignOnly(_signer())], transport_timeout_s=timeout, auth_timeout_s=timeout)
        output = device.shell("getprop ro.product.manufacturer; getprop ro.product.model", read_timeout_s=timeout)
    except NotTrusted:
        return Found(host)
    except (*_adb_errors(), AdbConnectionError, DeviceAuthError):
        return Found(host)
    finally:
        device.close()
    return Found(host, device_name(output), trusted=True)


def scan(
    network: ipaddress.IPv4Network,
    port: int = DEFAULT_PORT,
    check: Callable[[str, int], bool] = port_open,
    probe: Callable[[str, int], Found] = identify,
) -> list[Found]:
    hosts = open_hosts((str(h) for h in network.hosts()), port, check)
    return [probe(h, port) for h in sorted(hosts, key=ipaddress.IPv4Address)]
