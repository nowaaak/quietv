# Privacy report

```bash
quietv privacy
quietv privacy --list tcl-g09-google-tv --out privacy.md
```

The report shows, for every enabled app:

- who may use the **microphone**, the **camera** and the **location**, and whether the manufacturer
  granted it at the factory or you (or an app) did later,
- which **accessibility services** and **notification listeners** are on. Both can see a lot of what
  happens on the TV,
- which **ad and telemetry packages** from a device list are still enabled, with `--list`,
- package names that look like analytics or tracking. That part is only a guess from the name.

It does not show which servers an app talks to. That needs a look at the network traffic, which ADB
cannot provide.

quietv itself has location access on Android 10 and newer. Android only reveals the Wi-Fi network name
to apps with location access, and the launcher shows it in the top bar. quietv never reads your
position.

## Block ads and trackers with DNS

Debloating removes the packages that show ads. Apps you keep still load ads and report to trackers.
An ad-blocking DNS resolver catches that for every app on the TV:

```bash
quietv dns set adguard      # AdGuard DNS, dns.adguard-dns.com
quietv dns set dns4eu       # DNS4EU with ad blocking, noads.joindns4.eu
quietv dns set dns.example.org
quietv dns status
quietv dns reset            # back to the TV's default
```

The TV talks to the resolver over DNS-over-TLS on port 853. quietv waits until Android confirms the
connection and puts the old setting back if it does not within 15 seconds, so a network that blocks
port 853 never leaves the TV without DNS.

Blocking has a cost. Some streaming apps need hosts the lists block, and live streams can stall. On
some TVs lookups are slow for a minute after standby. See
[troubleshooting](troubleshooting.md#after-debloating) and switch back with `quietv dns reset` if an app
misbehaves.

Mullvad ended its public DNS service in November 2026, so it is not offered here.

**Pi-hole or AdGuard Home.** If you run one at home, it filters every device and you need no Private DNS
on the TV. Point the router's DNS at it. The
[Perflyst lists](https://github.com/Perflyst/PiHoleBlocklist) (`SmartTV.txt`, `AmazonFireTV.txt`,
`android-tracking.txt`) cover TV telemetry and Fire TV ads. Leave Private DNS on the TV at its
default, or it bypasses your Pi-hole.
## Weather

The launcher makes no network requests of its own unless you turn on the companion switch or the
weather. The weather is off by default. When you turn it on with `quietv weather on <town>` or in
Settings, System, Weather:

- your computer, or the TV when you search in Settings, asks `geocoding-api.open-meteo.com` for the
  town's position,
- the TV asks `api.open-meteo.com` for the current weather at that position, rounded to about 1 km,
  only when Home opens and at most once an hour,
- Open-Meteo sees the TV's IP address and the rounded position. quietv sends no device id, account or
  other data. Open-Meteo describes what it keeps in its [terms](https://open-meteo.com/en/terms).

`quietv weather off` stops the requests. The place stays in the config until you remove it.
