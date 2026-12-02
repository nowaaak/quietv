import argparse
import json
import os
import sys
import tempfile
from pathlib import Path

from quietv import (
    PACKAGE,
    __version__,
    backup,
    config,
    devicelist,
    dns,
    guard,
    install,
    pair,
    privacy,
    release,
    report,
    scan,
    state,
    themes,
    wallpaper,
    weather,
)
from quietv.devicelist import CATEGORIES, TIERS, DeviceListError
from quietv.packages import parse_package_list
from quietv.paths import backups_dir
from quietv.release import ReleaseError
from quietv.tv import DEFAULT_PORT, Tv, TvError, getprop, is_fire_os

PROBE_PROPS = (
    "ro.product.manufacturer",
    "ro.product.model",
    "ro.product.device",
    "ro.build.version.release",
    "ro.build.version.sdk",
    "ro.build.display.id",
)


class Abort(Exception):
    pass


def confirm(question: str, assume_yes: bool) -> None:
    if assume_yes:
        return
    if not sys.stdin.isatty():
        raise Abort(f"{question} Pass --yes to confirm when not running interactively.")
    answer = input(f"{question} [y/N] ").strip().lower()
    if answer not in ("y", "yes"):
        raise Abort("cancelled")


def format_note(note: str) -> str:
    return f"  ({note})" if note else ""


def progress(done: int, total: int) -> None:
    if sys.stdout.isatty():
        print(f"\r  upload {done}/{total}", end="" if done < total else "\n", flush=True)
    elif done == total:
        print(f"  uploaded {total} chunks")


def connect(args) -> Tv:
    host = args.host or os.environ.get("QUIETV_HOST")
    if not host:
        raise Abort("set the TV's IP address with --host or the QUIETV_HOST environment variable")
    print(f"Connecting to {host}:{args.port} (accept the debugging prompt on the TV if it appears)")
    tv = Tv(host, args.port)
    tv.connect()
    return tv


def cmd_probe(args) -> None:
    with connect(args) as tv:
        for prop in PROBE_PROPS:
            print(f"{prop} = {getprop(tv, prop)}")
        print(f"fire_os = {is_fire_os(tv)}")
        print(f"home = {install.current_home_package(tv) or PACKAGE}")
        if getprop(tv, "ro.adb.secure") == "0":
            print(
                "warning: this TV accepts ADB from any computer without asking. Switch debugging off in "
                "Developer options when you are done."
            )


def cmd_shell(args) -> None:
    with connect(args) as tv:
        sys.stdout.write(tv.shell(" ".join(args.command_line)))


def cmd_screenshot(args) -> None:
    remote = "/sdcard/quietv-screenshot.png"
    output = Path(args.output)
    if not args.output.strip() or output.is_dir() or args.output.endswith(("/", "\\")):
        raise Abort(f"give a file name for the screenshot, not a folder: {args.output!r}")
    if not output.resolve().parent.is_dir():
        raise Abort(f"the folder for {args.output} does not exist")
    with connect(args) as tv:
        try:
            tv.shell(f"screencap -p {remote}")
            tv.pull(remote, output)
        finally:
            tv.shell(f"rm -f {remote}")
    print(f"Saved {args.output}")


def cmd_backup(args) -> None:
    with connect(args) as tv:
        folder = backup.create(tv, Path(args.out) if args.out else backups_dir())
    print(f"Backup written to {folder}")


def cmd_debloat(args) -> None:
    device_list = devicelist.load(args.list)
    excluded = set(args.exclude or [])
    selected = [p for p in device_list.select(args.tier) if p.category not in excluded]
    print(f"{device_list.name} ({device_list.os}), tier '{args.tier}': {len(selected)} packages")
    for keep in device_list.keep:
        print(f"  keep {keep.id}: {keep.reason}")

    if args.dry_run and not (args.host or os.environ.get("QUIETV_HOST")):
        for p in selected:
            print(f"  disable {p.id} [{p.category}, {p.tier}]{format_note(p.note)}")
        print("Dry run without a TV, nothing changed. Pass --host to check what is installed.")
        return

    with connect(args) as tv:
        enabled = parse_package_list(tv.shell("pm list packages -e --user 0"))
        installed = [p for p in selected if p.id in enabled]
        skipped = len(selected) - len(installed)
        protected = guard.dynamic(tv, [p.id for p in installed])
        todo = []
        for p in installed:
            why = guard.reason(p.id, protected)
            if why:
                print(f"  keep {p.id}: protected, {why}")
            else:
                todo.append(p)
        for p in todo:
            print(f"  disable {p.id} [{p.category}, {p.tier}]{format_note(p.note)}")
        if skipped:
            print(f"  {skipped} listed packages are not installed or already disabled")
        if not todo:
            print("Nothing to do.")
            return
        if args.dry_run:
            print("Dry run, nothing changed.")
            return
        confirm(f"Disable {len(todo)} packages?", args.yes)
        if not args.no_backup:
            print(f"Backup written to {backup.create(tv, backups_dir())}")
        key, model = state.tv_key(tv), getprop(tv, "ro.product.model")
        done, failed = [], []
        try:
            for p in todo:
                out = install.disable_package(tv, p.id)
                if "disabled" in out:
                    done.append(p.id)
                else:
                    failed.append((p.id, out))
        except TvError as e:
            raise TvError(
                f"{e}\n{len(done)} of {len(todo)} packages were disabled before that, quietv check knows them. "
                "Connect again and repeat the debloat, or undo it with quietv restore."
            ) from e
        finally:
            state.save(key, model, added=done)
        print(f"Disabled {len(done)} of {len(todo)} packages.")
        for package, out in failed:
            print(f"  failed {package}: {out}")
        print("Undo with: quietv restore --backup <folder>   or   quietv restore --list " + args.list)


def cmd_restore(args) -> None:
    with connect(args) as tv:
        if args.list:
            device_list = devicelist.load(args.list)
            packages = {p.id for p in device_list.packages}
            if device_list.stock_launcher:
                packages.add(device_list.stock_launcher)
            commands = backup.enable_commands(packages)
            if device_list.stock_launcher and device_list.platform != "fireos":
                commands.append(f"cmd package set-home-activity --user 0 {device_list.stock_launcher}")
        else:
            folder = Path(args.backup) if args.backup else backup.latest(backups_dir())
            if not folder or not (folder / "packages_enabled.txt").is_file():
                raise Abort("no backup found, pass --backup <folder>")
            print(f"Restoring from {folder}")
            commands = backup.restore_plan(folder, parse_package_list(tv.shell("pm list packages -e --user 0")))
        if not commands:
            print("Nothing to restore.")
            return
        for command in commands:
            print(f"  {command}")
        confirm(f"Run {len(commands)} commands?", args.yes)
        for command in commands:
            tv.shell(command)
        state.record(tv, removed=parse_package_list(tv.shell("pm list packages -e --user 0")))
        print("Restored. Press Home on the remote.")


def cmd_check(args) -> None:
    with connect(args) as tv:
        recorded = state.disabled(tv)
        if not recorded:
            print("No record of packages quietv disabled on this TV. Run quietv debloat first.")
            return
        enabled = parse_package_list(tv.shell("pm list packages -e --user 0"))
        back = sorted(recorded & enabled)
        gone = recorded - parse_package_list(tv.shell("pm list packages -u --user 0"))
        if gone:
            state.record(tv, removed=gone)
        if not back:
            print(f"All {len(recorded - gone)} packages quietv disabled are still disabled.")
            return
        print(f"{len(back)} packages quietv disabled are enabled again, probably by a firmware update:")
        for package in back:
            print(f"  {package}")
        if not args.fix:
            print("Run quietv check --fix to disable them again.")
            return
        confirm(f"Disable {len(back)} packages again?", args.yes)
        if not args.no_backup:
            print(f"Backup written to {backup.create(tv, backups_dir())}")
        protected = guard.dynamic(tv, back)
        for package in back:
            why = guard.reason(package, protected)
            if why:
                print(f"  keep {package}: protected, {why}")
                state.record(tv, removed=[package])
                continue
            print(f"  {package}: {install.disable_package(tv, package)}")


def cmd_report(args) -> None:
    with connect(args) as tv:
        model = getprop(tv, "ro.product.model") or "tv"
        text = report.build(tv)
    out = Path(args.out or f"quietv-report-{backup.SAFE_NAME.sub('-', model).strip('-')}.md")
    out.write_text(text, encoding="utf-8")
    print(f"Report written to {out}")
    print("It lists the installed packages. Attach it to a device report on GitHub if you are happy to share that.")


def cmd_privacy(args) -> None:
    device_list = devicelist.load(args.list) if args.list else None
    with connect(args) as tv:
        text = privacy.build(tv, device_list)
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
        print(f"Privacy report written to {args.out}")
    else:
        sys.stdout.write(text)


def cmd_pair(args) -> None:
    host = args.host or os.environ.get("QUIETV_HOST")
    if not host:
        raise Abort("set the TV's IP address with --host or the QUIETV_HOST environment variable")
    adb = pair.find_adb()
    if not adb:
        raise Abort(
            "pairing needs Android's adb tool. Install the platform tools from "
            "https://developer.android.com/tools/releases/platform-tools and try again."
        )
    print(f"Pairing with {host}:{args.pair_port} using {adb}")
    pair.pair(adb, host, args.pair_port, args.code, args.connect_port)
    print(f"Done. The TV now accepts ADB on port {pair.LEGACY_PORT} until it restarts.")
    print("Run quietv probe and accept the prompt on the TV.")


def cmd_install(args) -> None:
    with tempfile.TemporaryDirectory() as tmp:
        if args.apk:
            apk = Path(args.apk)
            if not apk.is_file():
                raise Abort(f"no such file: {apk}")
        else:
            print("Downloading the latest release from GitHub")
            apk, tag = release.download_latest(Path(tmp))
            print(f"  {apk.name} ({tag}), checksum verified")

        with connect(args) as tv:
            fire = is_fire_os(tv)
            stock = args.stock_launcher or install.current_home_package(tv)
            mode = args.mode
            if mode == "auto":
                mode = "redirect" if fire or stock in install.REDIRECT_HOMES else "replace"
            if mode == "redirect" and not fire and not stock:
                raise Abort("the redirect needs the stock home package, pass --stock-launcher")
            print(f"Installing {apk.name}")
            install.install_apk(tv, apk, progress)
            install.start_launcher(tv)
            if mode == "redirect":
                if fire:
                    print("Fire OS: switching on the Home redirect (accessibility service)")
                else:
                    print(f"Redirecting {stock} to quietv (accessibility service). {stock} stays enabled.")
                    config.push(tv, install.with_redirect(config.pull(tv), stock))
                install.redirect_on(tv)
            else:
                users = install.user_count(tv)
                if users > 1:
                    print(
                        f"  warning: this TV has {users} users. Other profiles keep their own home screen, and "
                        "some firmware crashes when their stock launcher is disabled. Remove the extra users "
                        "or use --mode redirect."
                    )
                install.make_default_home(tv)
                if not install.home_is_quietv(tv):
                    raise Abort(
                        "Android did not accept quietv as Home, so nothing was disabled. "
                        "Try: quietv install --mode redirect"
                    )
                stock_guard = guard.reason(stock, {}) if stock else None
                if stock_guard:
                    print(f"  keeping the stock launcher {stock}: {stock_guard}")
                elif stock and not args.keep_stock_launcher:
                    confirm(
                        f"Disable the stock launcher {stock}? Android TV keeps it as Home otherwise. "
                        "quietv restore brings it back.",
                        args.yes,
                    )
                    print(f"  {install.disable_package(tv, stock)}")
            install.start_launcher(tv)
    print("Installed. Press Home on the remote.")


def cmd_update(args) -> None:
    with tempfile.TemporaryDirectory() as tmp:
        if args.apk:
            apk, version = Path(args.apk), None
            if not apk.is_file():
                raise Abort(f"no such file: {apk}")
        else:
            print("Downloading the latest release from GitHub")
            apk, tag = release.download_latest(Path(tmp))
            version = tag.lstrip("v")
            print(f"  {apk.name} ({tag}), checksum verified")
        with connect(args) as tv:
            installed = install.installed_version(tv)
            if installed is None:
                raise Abort("quietv is not installed on this TV. Run quietv install first.")
            if version and not args.force and install.version_key(installed) >= install.version_key(version):
                print(f"quietv {installed} is up to date.")
                return
            print(f"Updating quietv {installed} to {version or apk.name}. Settings stay as they are.")
            redirect = install.redirect_enabled(tv)
            install.install_apk(tv, apk, progress)
            if redirect:
                install.start_launcher(tv)
            print(f"Updated to {install.installed_version(tv)}.")


def cmd_config(args) -> None:
    if args.action == "check":
        problems = config.validate(json.loads(Path(args.file).read_text(encoding="utf-8")))
        if problems:
            raise Abort("invalid config:\n  " + "\n  ".join(problems))
        print("Config is valid.")
        return
    with connect(args) as tv:
        if args.action == "push":
            pushed = json.loads(Path(args.file).read_text(encoding="utf-8"))
            config.push(tv, pushed)
            install.start_launcher(tv)
            print("Config applied.")
            for warning in config.unreachable_shortcuts(pushed, config.global_keys(tv)):
                print(f"  warning: {warning}")
        else:
            text = json.dumps(config.pull(tv), indent=2) + "\n"
            if args.file:
                Path(args.file).write_text(text, encoding="utf-8")
                print(f"Saved {args.file}")
            else:
                sys.stdout.write(text)


def cmd_theme(args) -> None:
    if args.action == "list":
        for name, preset in themes.PRESETS.items():
            print(f"{name:10} {'light' if preset.light else 'dark'}")
        return
    if args.action == "apply":
        theme = themes.load(args.source)
        image = wallpaper.read_image(theme.image) if theme.image else None
        with connect(args) as tv:
            updated = themes.merge(config.pull(tv), theme)
            for warning in themes.contrast_warnings(updated):
                print(f"  warning: {warning}")
            if image is not None:
                print("Uploading the wallpaper")
                wallpaper.upload(tv, image, progress)
            config.push(tv, updated)
            install.start_launcher(tv)
        print("Theme applied.")
        return
    image = None if args.off else wallpaper.read_image(Path(args.source))
    with connect(args) as tv:
        current = config.pull(tv)
        settings = current.get("wallpaper", {})
        if image is None:
            wallpaper.clear(tv)
            current["wallpaper"] = {**settings, "enabled": False}
        else:
            print("Uploading the wallpaper")
            wallpaper.upload(tv, image, progress)
            current["wallpaper"] = {"enabled": True, "dim": settings.get("dim", 30) if args.dim is None else args.dim}
        config.push(tv, current)
        install.start_launcher(tv)
    print("Wallpaper removed." if image is None else "Wallpaper set.")


def cmd_screensaver(args) -> None:
    with connect(args) as tv:
        current = tv.shell("settings get secure screensaver_components").strip()
        enabled = tv.shell("settings get secure screensaver_enabled").strip() == "1"
        if args.action == "status":
            ours = current == install.SCREENSAVER
            print(f"Screensaver {'on' if enabled else 'off'}: {'quietv clock' if ours else current or 'none'}")
        elif args.action == "on":
            install.screensaver_on(tv)
            print("Screensaver set to the quietv clock. Change the delay in the TV's screensaver settings.")
        else:
            if current != install.SCREENSAVER:
                print("The quietv clock is not the screensaver. Nothing changed.")
                return
            install.screensaver_off(tv)
            print("quietv clock removed. The TV uses its own screensaver again.")


def cmd_weather(args) -> None:
    units = "fahrenheit" if args.fahrenheit else "celsius" if args.celsius else None
    with connect(args) as tv:
        current = config.pull(tv)
        if args.action == "status":
            print(weather.describe(current))
            return
        if args.action == "off":
            changed = weather.updated(current, enabled=False)
        else:
            changed = weather.updated(current, enabled=True, place=_weather_place(tv, args), units=units)
        config.push(tv, changed)
        install.start_launcher(tv)
    print(weather.describe(changed))
    if args.action == "on":
        print("The launcher asks Open-Meteo for the weather at most once an hour, when Home opens.")


def _weather_place(tv: Tv, args) -> weather.Place | None:
    if args.lat is not None:
        return weather.Place(args.place or "", "", "", round(args.lat, 2), round(args.lon, 2))
    if not args.place:
        return None
    lang = weather.language(getprop(tv, "persist.sys.locale") or getprop(tv, "ro.product.locale"))
    matches = weather.search(args.place, lang)
    if not matches:
        raise Abort(f"Open-Meteo knows no place called {args.place!r}")
    if args.pick > len(matches):
        raise Abort(f"--pick {args.pick}: there are only {len(matches)} matches for {args.place!r}")
    place = matches[args.pick - 1]
    print(f"Using {place.describe()} ({place.latitude}, {place.longitude})")
    others = [f"  --pick {i}: {p.describe()}" for i, p in enumerate(matches, 1) if i != args.pick]
    if others:
        print("Other matches:")
        print("\n".join(others))
    return place


def cmd_redirect(args) -> None:
    with connect(args) as tv:
        if args.action == "on":
            install.redirect_on(tv)
            print("Home redirect on.")
        elif args.action == "off":
            install.redirect_off(tv)
            print("Home redirect off. Home opens the stock home screen again.")
        else:
            print("Home redirect is " + ("on" if install.redirect_enabled(tv) else "off"))


def cmd_dns(args) -> None:
    with connect(args) as tv:
        if args.action == "status":
            current = dns.state(tv)
            line = current.describe()
            if current.mode == "hostname":
                line += ", working" if dns.validated(tv, current.host) else ", not confirmed by the TV"
            print(line)
        elif args.action == "set":
            host = dns.resolve_target(args.target)
            print(f"Switching to {host} and waiting until the TV confirms it (up to {dns.WAIT_SECONDS} s)")
            previous = dns.use_host(tv, host)
            print(f"Private DNS: {host}. Before: {previous.describe()}. Undo with quietv dns reset.")
        else:
            previous = dns.reset(tv)
            print(f"Private DNS back to the TV's default. Before: {previous.describe()}.")


def cmd_scan(args) -> None:
    network = scan.parse_network(args.subnet) if args.subnet else scan.local_network()
    print(f"Looking for TVs with ADB on port {args.port} in {network}")
    found = scan.scan(network, args.port)
    if not found:
        print("No TV found. Check that ADB debugging is on and the TV is awake, or pass --subnet.")
        return
    width = max(len(f.host) for f in found)
    for item in found:
        print(f"  {item.host.ljust(width)}  {item.describe()}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="quietv",
        description="Debloat Android TV, Google TV and Fire TV over ADB and install the quietv launcher.",
    )
    parser.add_argument("--version", action="version", version=f"quietv {__version__}")
    parser.add_argument("--host", help="TV IP address (or set QUIETV_HOST)")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT, help="ADB port (default 5555)")
    sub = parser.add_subparsers(dest="command", required=True, metavar="command")

    p = sub.add_parser("probe", help="show model, Android version, firmware and current home")
    p.set_defaults(func=cmd_probe)

    p = sub.add_parser("shell", help="run one shell command on the TV")
    p.add_argument("command_line", nargs=argparse.REMAINDER, metavar="command")
    p.set_defaults(func=cmd_shell)

    p = sub.add_parser("screenshot", help="save a screenshot of the TV as PNG")
    p.add_argument("output")
    p.set_defaults(func=cmd_screenshot)

    p = sub.add_parser("backup", help="save packages, settings and home activity")
    p.add_argument("--out", help="parent folder (default: the quietv config folder)")
    p.set_defaults(func=cmd_backup)

    p = sub.add_parser("debloat", help="disable the packages of a device list")
    p.add_argument("list", help="path to a devices/*.toml file, or its name to fetch it from GitHub")
    p.add_argument("--tier", choices=TIERS, default="recommended", help="how far to go (default recommended)")
    p.add_argument(
        "--exclude",
        action="append",
        choices=CATEGORIES,
        metavar="CATEGORY",
        help="skip a category, e.g. streaming or cast (repeatable)",
    )
    p.add_argument("--dry-run", action="store_true", help="only show what would be disabled")
    p.add_argument("--no-backup", action="store_true", help="skip the automatic backup")
    p.add_argument("--yes", "-y", action="store_true", help="do not ask for confirmation")
    p.set_defaults(func=cmd_debloat)

    p = sub.add_parser("restore", help="undo a debloat from a backup or a device list")
    group = p.add_mutually_exclusive_group()
    group.add_argument("--backup", help="backup folder (default: the newest one)")
    group.add_argument("--list", help="re-enable every package of a device list")
    p.add_argument("--yes", "-y", action="store_true", help="do not ask for confirmation")
    p.set_defaults(func=cmd_restore)

    p = sub.add_parser("check", help="find packages a firmware update enabled again")
    p.add_argument("--fix", action="store_true", help="disable them again")
    p.add_argument("--no-backup", action="store_true", help="skip the automatic backup before --fix")
    p.add_argument("--yes", "-y", action="store_true", help="do not ask for confirmation")
    p.set_defaults(func=cmd_check)

    p = sub.add_parser("report", help="write a device report for a GitHub issue")
    p.add_argument("--out", help="file name (default: quietv-report-<model>.md)")
    p.set_defaults(func=cmd_report)

    p = sub.add_parser("privacy", help="list apps that can use the microphone, camera or location")
    p.add_argument("--list", help="device list to check for ads and telemetry that are still enabled")
    p.add_argument("--out", help="write the report to a file instead of the screen")
    p.set_defaults(func=cmd_privacy)

    p = sub.add_parser("pair", help="pair with wireless debugging (Android 11+) and open port 5555")
    p.add_argument("pair_port", type=int, help="port shown under 'Pair device with pairing code'")
    p.add_argument("code", help="six-digit pairing code")
    p.add_argument("connect_port", type=int, help="port shown under 'IP address and port'")
    p.set_defaults(func=cmd_pair)

    p = sub.add_parser("install", help="install the launcher and make it the home screen")
    p.add_argument("--apk", help="local APK instead of the latest GitHub release")
    p.add_argument("--stock-launcher", help="package of the stock launcher (default: the current home)")
    p.add_argument("--keep-stock-launcher", action="store_true", help="do not disable the stock launcher")
    p.add_argument(
        "--mode",
        choices=("auto", "replace", "redirect"),
        default="auto",
        help="replace the stock home, or keep it and redirect Home to quietv (default: auto, redirect on "
        "Fire TV and Google TV)",
    )
    p.add_argument("--yes", "-y", action="store_true", help="do not ask for confirmation")
    p.set_defaults(func=cmd_install)

    p = sub.add_parser("update", help="update the launcher in place, keeping its settings")
    p.add_argument("--apk", help="local APK instead of the latest GitHub release")
    p.add_argument("--force", action="store_true", help="install even if the TV has the same or a newer version")
    p.set_defaults(func=cmd_update)

    p = sub.add_parser("config", help="push, pull or check the launcher config")
    p.add_argument("action", choices=("push", "pull", "check"))
    p.add_argument("file", nargs="?", help="JSON file (required for push and check)")
    p.set_defaults(func=cmd_config)

    p = sub.add_parser("theme", help="list or apply themes and set a wallpaper")
    p.add_argument("action", choices=("list", "apply", "wallpaper"))
    p.add_argument("source", nargs="?", help="theme name or theme file for apply, image file for wallpaper")
    p.add_argument("--dim", type=int, help="wallpaper dimming in percent, 0 to 80 (default 30)")
    p.add_argument("--off", action="store_true", help="remove the wallpaper")
    p.set_defaults(func=cmd_theme)

    p = sub.add_parser("dns", help="block ads for every app with an encrypted DNS resolver")
    p.add_argument("action", choices=("status", "set", "reset"))
    p.add_argument("target", nargs="?", help=f"for set: {', '.join(dns.PRESETS)} or a DNS-over-TLS host name")
    p.set_defaults(func=cmd_dns)

    p = sub.add_parser("scan", help="find TVs with ADB on the local network")
    p.add_argument("--subnet", help="network to search, for example 192.168.1.0/24 (default: this computer's /24)")
    p.set_defaults(func=cmd_scan)
    p = sub.add_parser("weather", help="show the weather on the home screen (asks Open-Meteo once an hour)")
    p.add_argument("action", choices=("on", "off", "status"))
    p.add_argument("place", nargs="?", help="town to look up for on, or its label with --lat and --lon")
    p.add_argument("--pick", type=int, default=1, help="which match to use when several towns share the name")
    p.add_argument("--lat", type=float, help="latitude instead of a town lookup")
    p.add_argument("--lon", type=float, help="longitude instead of a town lookup")
    unit = p.add_mutually_exclusive_group()
    unit.add_argument("--celsius", action="store_true", help="show degrees Celsius")
    unit.add_argument("--fahrenheit", action="store_true", help="show degrees Fahrenheit")
    p.set_defaults(func=cmd_weather)

    p = sub.add_parser("screensaver", help="use the quietv clock as screensaver")
    p.add_argument("action", choices=("on", "off", "status"))
    p.set_defaults(func=cmd_screensaver)

    for name, text in (
        ("redirect", "switch the Home redirect on or off (Fire TV, Google TV)"),
        ("firetv", "same as redirect"),
    ):
        p = sub.add_parser(name, help=text)
        p.add_argument("action", choices=("on", "off", "status"))
        p.set_defaults(func=cmd_redirect)
    return parser


def _check_weather_args(parser: argparse.ArgumentParser, args) -> None:
    if (args.lat is None) != (args.lon is None):
        parser.error("--lat and --lon go together")
    if args.lat is not None and not (-90 <= args.lat <= 90 and -180 <= args.lon <= 180):
        parser.error("--lat must be from -90 to 90 and --lon from -180 to 180")
    if args.pick < 1:
        parser.error("--pick starts at 1")
    if args.action != "on" and (args.place or args.lat is not None or args.fahrenheit or args.celsius):
        parser.error(f"weather {args.action} takes no place or units")
    if args.place and len(args.place) > config.MAX_PLACE_LENGTH:
        parser.error(f"the place name has at most {config.MAX_PLACE_LENGTH} characters")


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command == "config" and args.action in ("push", "check") and not args.file:
        parser.error(f"config {args.action} needs a file")
    if args.command == "shell" and not args.command_line:
        parser.error("shell needs a command")
    if args.command == "dns" and (args.action == "set") != bool(args.target):
        parser.error("dns set needs a resolver, the other actions take none")
    if args.command == "pair" and not (args.code.isdigit() and len(args.code) == 6):
        parser.error("the pairing code has six digits")
    if args.command == "theme":
        if args.action == "apply" and not args.source:
            parser.error("theme apply needs a theme name or file")
        if args.action == "wallpaper" and bool(args.source) == args.off:
            parser.error("theme wallpaper needs an image file or --off")
        if args.dim is not None and not 0 <= args.dim <= config.MAX_DIM:
            parser.error(f"--dim must be from 0 to {config.MAX_DIM}")
    if args.command == "weather":
        _check_weather_args(parser, args)
    try:
        args.func(args)
    except (
        Abort,
        weather.WeatherError,
        TvError,
        DeviceListError,
        ReleaseError,
        config.ConfigError,
        pair.PairError,
        dns.DnsError,
        scan.ScanError,
        ValueError,
        OSError,
    ) as e:
        print(f"quietv: {e}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\nquietv: interrupted", file=sys.stderr)
        return 130
    return 0
