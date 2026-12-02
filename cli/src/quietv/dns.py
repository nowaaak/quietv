import re
import time
from collections.abc import Callable
from dataclasses import dataclass

from quietv.tv import Shell

PRESETS = {
    "adguard": "dns.adguard-dns.com",
    "dns4eu": "noads.joindns4.eu",
}
HOSTNAME_RE = re.compile(r"^(?=.{1,253}$)(?:[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?\.)+[A-Za-z]{2,63}$")
VALIDATED_RE = re.compile(r"PrivateDnsServerName: (\S+) ValidatedPrivateDnsAddresses: \[([^\]]*)\]")
MODES = ("off", "opportunistic", "hostname")
WAIT_SECONDS = 15
POLL_SECONDS = 1.0


class DnsError(Exception):
    pass


@dataclass(frozen=True)
class DnsState:
    mode: str
    host: str

    def describe(self) -> str:
        if self.mode == "hostname":
            return f"Private DNS: {self.host}"
        if self.mode == "off":
            return "Private DNS off"
        if self.mode == "opportunistic":
            return "Private DNS automatic"
        return "Private DNS: the TV's default"


def resolve_target(target: str) -> str:
    host = PRESETS.get(target.lower(), target.strip().lower())
    if not HOSTNAME_RE.match(host):
        raise DnsError(f"not a DNS-over-TLS host name: {target!r}. Use {', '.join(PRESETS)} or a host name.")
    return host


def _setting(tv: Shell, name: str) -> str:
    value = tv.shell(f"settings get global {name}").strip()
    return "" if value == "null" else value


def state(tv: Shell) -> DnsState:
    return DnsState(_setting(tv, "private_dns_mode"), _setting(tv, "private_dns_specifier"))


def validated(tv: Shell, host: str) -> bool:
    output = tv.shell("dumpsys connectivity")
    return any(name == host and addresses.strip() for name, addresses in VALIDATED_RE.findall(output))


def _write(tv: Shell, target: DnsState) -> None:
    if target.host:
        tv.shell(f"settings put global private_dns_specifier {target.host}")
    else:
        tv.shell("settings delete global private_dns_specifier")
    if target.mode in MODES:
        tv.shell(f"settings put global private_dns_mode {target.mode}")
    else:
        tv.shell("settings delete global private_dns_mode")


def use_host(
    tv: Shell,
    host: str,
    wait: float = WAIT_SECONDS,
    sleep: Callable[[float], None] = time.sleep,
) -> DnsState:
    previous = state(tv)
    _write(tv, DnsState("hostname", host))
    waited = 0.0
    while waited < wait:
        sleep(POLL_SECONDS)
        waited += POLL_SECONDS
        if validated(tv, host):
            return previous
    _write(tv, previous)
    raise DnsError(
        f"the TV could not reach {host} over DNS-over-TLS (port 853) within {int(wait)} seconds. "
        f"The previous setting is back: {previous.describe()}."
    )


def reset(tv: Shell) -> DnsState:
    previous = state(tv)
    _write(tv, DnsState("", ""))
    return previous
