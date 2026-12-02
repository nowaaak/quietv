# Configuration

quietv keeps its settings on the TV. You can change most of them in the launcher's Settings screen and
by holding OK on a tile. For everything else, or to set up several TVs the same way, use a JSON file:

```bash
quietv config pull my-tv.json     # save the current settings
quietv config check my-tv.json    # validate without touching the TV
quietv config push my-tv.json     # apply and bring the launcher to the front
```

`push` replaces the whole config. Keys you leave out fall back to their defaults, except `order`: a
file without it keeps the tiles where they are. Reset the order in Settings, Apps.

## Example

```json
{
  "version": 1,
  "favorites": ["com.netflix.ninja", "com.google.android.youtube.tv", "com.spotify.tv.android"],
  "hidden": ["com.mediatek.wwtv.tvcenter"],
  "columns": 5,
  "accent": "#6EE7B7",
  "theme": "graphite",
  "liveTvPackage": "com.mediatek.wwtv.tvcenter"
}
```

More in [examples/](examples/).

## Keys

| Key | Default | Meaning |
|---|---|---|
| `version` | `1` | Format version. Always 1 for now. |
| `favorites` | `[]` | Package names for the favourites row, in order. Missing apps are skipped. The row has as many slots as `columns`. |
| `hidden` | `[]` | Packages never shown as tiles. |
| `extraApps` | `[]` | Apps without a TV launcher entry to show anyway, such as Silk on Fire TV. Favourites are added automatically. |
| `columns` | `5` | Tiles per row, 3 to 8. The tiles shrink to fit. |
| `accent` | `"#6EE7B7"` | Focus ring, status dots and the "Selected" label, as `#RRGGBB`. |
| `theme` | `"graphite"` | A bundled theme: `"graphite"`, `"sand"` or `"glass"`. Older names still work: `"dark"`, `"midnight"`, `"slate"` and `"forest"` mean Graphite, `"light"` and `"paper"` mean Sand. |
| `colors` | `{}` | Your own colours on top of the theme, each as `#RRGGBB`: `background`, `surface` (tiles, menus), `text`, `textMuted` (clock date, hints, labels) and `line`. Leave a key out to keep the theme's colour. See [themes.md](themes.md). |
| `tileRadius` | `14` | Tile corner radius in dp, 0 (square) to 24. |
| `wallpaper.enabled` | `false` | Show the wallpaper image. Set one with `quietv theme wallpaper`. Without an image this does nothing. |
| `wallpaper.scene` | `""` | A built-in landscape instead of your picture: `"mountains"`, `"lake"`, `"dunes"` or `"forest"`. Needs `wallpaper.enabled`. Empty shows the picture set with `quietv theme wallpaper`. |
| `wallpaper.dim` | `30` | How much the wallpaper is darkened (or lightened on a light theme), 0 to 80 percent. quietv dims more if text would be hard to read. On Glass that applies only behind the clock and the tiles, the middle of the screen follows this value alone. |
| `liveTvPackage` | `""` | The TV's tuner app, offered at the end of the Inputs menu. Empty hides the entry. HDMI entries open in this app first, so no "Open with" choice appears. |
| `inputsKey` | `false` | Answer the remote's Input key with the quietv Inputs menu. For TVs whose Input key does nothing once the stock launcher is disabled. |
| `homeRedirect.enabled` | `true` | Open quietv when the stock home appears. Only acts if the accessibility service is on, see [fire-tv.md](fire-tv.md) and [google-tv.md](google-tv.md). |
| `homeRedirect.stockHomePackage` | `""` | The home app to redirect. Empty means `com.amazon.tv.launcher` on Fire OS and nothing elsewhere. `quietv install` fills it in on Google TV. |
| `homeRedirect.classHint` | `"HomeActivity"` | Part of the stock home activity's class name. Other activities of the same app, such as its settings, are left alone. |
| `homeRedirect.showStockHomeTile` | `false` | Add a tile that opens the stock home once. |
| `shortcuts` | `{}` | Keys that open something on the home screen. A key is `"0"` to `"9"`, `"red"`, `"green"`, `"yellow"`, `"blue"` or the Android key name in lower case without `KEYCODE_`, such as `"guide"`, `"info"` or `"captions"`. Navigation, volume, power, Back, Home, Menu and Search keep their usual job. Many TVs hand some keys, often Settings and Input, and on Fire TV the number keys, to a system app before any app sees them. `quietv config push` names shortcuts on such keys. Each key maps to a package name or to an action: `quietv:inputs`, `quietv:search`, `quietv:settings` (the quietv settings) or `quietv:quick` (a small panel with Wi-Fi, Bluetooth, picture, sound and the TV settings). Assign apps on the TV too: hold OK on a tile, Assign to key, then press any key. |
| `startup.app` | `""` | App to open once after the TV restarts. |
| `startup.input` | `""` | TV input to open once after a restart instead: `"last"` for the input you used last, or an input id from `quietv report`. Use `app` or `input`, not both. |
| `companion.mode` | `"off"` | `"send"`, `"receive"` or `"off"`. See below. |
| `companion.host` | `""` | Address of the receiving device, for `"send"`. |
| `companion.port` | `47201` | TCP port, 1024 to 65535. |
| `companion.token` | `""` | Shared secret, at least 16 letters, digits, `-` or `_`. Required unless the mode is `"off"`. |
| `order` | `[]` | Every tile in the order you moved them to, favourites first. The first `columns` entries form the favourites row. `quietv config pull` writes it, so a reinstall keeps your order. Apps not listed follow `favorites`, then sort by name. |

Configs from quietv 0.2 and older call `homeRedirect` `fireTv`, with the keys `redirectHome`,
`stockHomePackage`, `stockHomeClassHint` and `showStockHomeTile`. They still work. `quietv config pull`
writes the new name.
| `weather.enabled` | `false` | Show the weather next to the date. Needs `latitude` and `longitude`. See [Weather](#weather). |
| `weather.place` | `""` | Name shown in the settings, at most 60 characters. |
| `weather.latitude` | none | -90 to 90. Set it with `quietv weather on <town>`. |
| `weather.longitude` | none | -180 to 180. |
| `weather.units` | `"celsius"` | `"celsius"` or `"fahrenheit"`. |

Package names: `quietv shell pm list packages` lists all of them. In the launcher, hold OK on a tile
and choose App info.

## Weather

Off by default. Turn it on from a computer:

```bash
quietv weather on Berlin
quietv weather on Springfield --pick 3     # when several towns share the name
quietv weather on Home --lat 52.52 --lon 13.41 --fahrenheit
quietv weather off
quietv weather status
```

`quietv weather on` looks the town up with Open-Meteo's geocoding from your computer, rounds the
position to two decimals (about 1 km) and writes it into the config. On the TV, Settings, System,
Weather does the same: type a town, pick it from the list, and turn the weather on or off there.

The launcher asks `api.open-meteo.com` for the current temperature and sky only when Home opens, and at
most once an hour, even when a request fails. It shows nothing if the last answer is older than three
hours. Open-Meteo needs no account or key. It sees the TV's IP address and the rounded position. See
[privacy.md](privacy.md#weather).

## After a restart

`startup` runs once per restart of the TV, and only within five minutes of it. Many TVs do not restart
when you switch them off with the remote, they only go to standby. On those, `startup` runs after a
power cut or a restart from the settings.

## Companion switch

For a TV with a streaming stick on one of its HDMI ports. On the stick, the Inputs button opens a menu
with the TV's own inputs. "Switch to TV" asks the TV, over the local network, to bring its own quietv
home screen to the front. Picking an input, such as the HDMI port of a game console, asks the TV to
switch to it. The TV only opens inputs it lists itself. A TV that still runs quietv 0.8 or older only
offers "Switch to TV".

On the TV (`receive`), quietv runs a small foreground service that listens on `companion.port` and
accepts a request only from a private network address with the right token. On the stick (`send`), set
the TV's address as `companion.host`. Use the same token on both. Generate one with
`python -c "import secrets; print(secrets.token_urlsafe(24))"`.

The traffic is plain HTTP inside your home network. The token keeps other devices on the network from
triggering the switch, but anyone who can read your network traffic can read it too.
