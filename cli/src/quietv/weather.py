import json
import urllib.parse
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass

from quietv.config import MAX_PLACE_LENGTH

GEOCODING = "https://geocoding-api.open-meteo.com/v1/search"
MATCHES = 5


class WeatherError(Exception):
    pass


@dataclass(frozen=True)
class Place:
    name: str
    region: str
    country: str
    latitude: float
    longitude: float

    def describe(self) -> str:
        return ", ".join(part for part in (self.name, self.region, self.country) if part)


def _fetch(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": "quietv-cli"})
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            return response.read()
    except OSError as e:
        raise WeatherError(f"cannot reach Open-Meteo: {e}") from e


def language(locale: str) -> str:
    code = locale.strip().split("-")[0].split("_")[0].lower()
    return code if len(code) == 2 and code.isalpha() else "en"


def search(name: str, lang: str = "en", fetch: Callable[[str], bytes] | None = None) -> list[Place]:
    query = urllib.parse.urlencode({"name": name, "count": MATCHES, "language": lang, "format": "json"})
    try:
        data = json.loads((fetch or _fetch)(f"{GEOCODING}?{query}"))
    except ValueError as e:
        raise WeatherError(f"Open-Meteo sent an answer quietv cannot read: {e}") from e
    places = []
    for result in data.get("results") or []:
        try:
            places.append(
                Place(
                    name=str(result["name"])[:MAX_PLACE_LENGTH],
                    region=str(result.get("admin1", "")),
                    country=str(result.get("country", "")),
                    latitude=round(float(result["latitude"]), 2),
                    longitude=round(float(result["longitude"]), 2),
                )
            )
        except (KeyError, TypeError, ValueError):
            continue
    return places


def updated(current: dict, *, enabled: bool, place: Place | None = None, units: str | None = None) -> dict:
    weather = dict(current.get("weather") or {})
    if place is not None:
        weather.update(place=place.name, latitude=place.latitude, longitude=place.longitude)
    if units is not None:
        weather["units"] = units
    if enabled and weather.get("latitude") is None:
        raise WeatherError("no place set yet: quietv weather on <town>")
    weather["enabled"] = enabled
    return {**current, "weather": weather}


def describe(current: dict) -> str:
    weather = current.get("weather") or {}
    if weather.get("latitude") is None:
        return "Weather is off. No place set."
    place = weather.get("place") or f"{weather['latitude']}, {weather['longitude']}"
    state = "on" if weather.get("enabled") else "off"
    return f"Weather is {state}: {place} ({weather.get('units', 'celsius')})"
