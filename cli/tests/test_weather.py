import json

import pytest

from quietv import cli, config, install, weather

BERLIN = {
    "results": [
        {
            "name": "Berlin",
            "admin1": "Land Berlin",
            "country": "Deutschland",
            "latitude": 52.52437,
            "longitude": 13.41053,
        },
        {"name": "Berlin", "admin1": "Wisconsin", "country": "USA", "latitude": 43.96804, "longitude": -88.94345},
    ]
}


def fetch_from(answer):
    calls = []

    def fetch(url: str) -> bytes:
        calls.append(url)
        return json.dumps(answer).encode()

    return fetch, calls


def test_search_rounds_to_about_one_kilometre():
    fetch, calls = fetch_from(BERLIN)
    places = weather.search("Berlin", "de", fetch)
    assert places[0] == weather.Place("Berlin", "Land Berlin", "Deutschland", 52.52, 13.41)
    assert places[1].describe() == "Berlin, Wisconsin, USA"
    assert "name=Berlin" in calls[0] and "language=de" in calls[0] and "count=5" in calls[0]


def test_search_without_results_is_empty():
    fetch, _ = fetch_from({"generationtime_ms": 0.1})
    assert weather.search("Nowhere", fetch=fetch) == []


def test_search_skips_broken_entries():
    fetch, _ = fetch_from({"results": [{"name": "A"}, {"name": "B", "latitude": 1, "longitude": 2}]})
    assert [p.name for p in weather.search("x", fetch=fetch)] == ["B"]


def test_unreadable_answer_is_a_clean_error():
    with pytest.raises(weather.WeatherError):
        weather.search("x", fetch=lambda url: b"<html>")


@pytest.mark.parametrize(("locale", "expected"), [("de-DE", "de"), ("pt_PT", "pt"), ("", "en"), ("zzz", "en")])
def test_language_comes_from_the_tv_locale(locale, expected):
    assert weather.language(locale) == expected


def test_turning_on_needs_a_place():
    with pytest.raises(weather.WeatherError):
        weather.updated({}, enabled=True)


def test_updated_config_is_valid():
    place = weather.Place("Berlin", "", "", 52.52, 13.41)
    changed = weather.updated({"columns": 6}, enabled=True, place=place, units="fahrenheit")
    assert changed["columns"] == 6
    assert changed["weather"] == {
        "enabled": True,
        "place": "Berlin",
        "latitude": 52.52,
        "longitude": 13.41,
        "units": "fahrenheit",
    }
    assert config.validate(changed) == []
    off = weather.updated(changed, enabled=False)
    assert off["weather"]["enabled"] is False and off["weather"]["place"] == "Berlin"


@pytest.mark.parametrize(
    ("value", "message"),
    [
        ({"enabled": True}, "weather.enabled needs weather.latitude and weather.longitude"),
        ({"latitude": 10}, "go together"),
        ({"latitude": 91, "longitude": 0}, "weather.latitude must be a number from -90 to 90"),
        ({"latitude": True, "longitude": 0}, "weather.latitude"),
        ({"units": "kelvin"}, "weather.units"),
        ({"place": "x" * 61}, "weather.place"),
        ({"city": "Berlin"}, "weather: unknown key 'city'"),
        ([], "weather must be an object"),
    ],
)
def test_invalid_weather_is_reported(value, message):
    problems = config.validate({"weather": value})
    assert any(message in p for p in problems), problems


@pytest.fixture
def tv_config(monkeypatch, fake_tv):
    state = {"pushed": None, "current": {"columns": 6}}
    tv = fake_tv({"getprop persist.sys.locale": "de-DE\n"})
    monkeypatch.setattr(cli, "connect", lambda args: tv)
    monkeypatch.setattr(config, "pull", lambda tv: state["current"])
    monkeypatch.setattr(config, "push", lambda tv, value: state.update(pushed=value))
    monkeypatch.setattr(install, "start_launcher", lambda tv: None)
    return state


def test_weather_on_looks_up_the_town(tv_config, monkeypatch, capsys):
    monkeypatch.setattr(weather, "_fetch", fetch_from(BERLIN)[0])
    assert cli.main(["weather", "on", "Berlin", "--pick", "2"]) == 0
    pushed = tv_config["pushed"]["weather"]
    assert (pushed["latitude"], pushed["longitude"], pushed["enabled"]) == (43.97, -88.94, True)
    out = capsys.readouterr().out
    assert "Using Berlin, Wisconsin, USA" in out and "--pick 1: Berlin, Land Berlin, Deutschland" in out


def test_weather_on_with_coordinates_skips_the_lookup(tv_config, monkeypatch):
    monkeypatch.setattr(weather, "_fetch", lambda url: pytest.fail("no lookup expected"))
    assert cli.main(["weather", "on", "Home", "--lat", "52.123", "--lon", "13.456", "--fahrenheit"]) == 0
    assert tv_config["pushed"]["weather"] == {
        "enabled": True,
        "place": "Home",
        "latitude": 52.12,
        "longitude": 13.46,
        "units": "fahrenheit",
    }


def test_weather_on_unknown_town_changes_nothing(tv_config, monkeypatch, capsys):
    monkeypatch.setattr(weather, "_fetch", fetch_from({})[0])
    assert cli.main(["weather", "on", "Nowhere"]) == 1
    assert tv_config["pushed"] is None
    assert "knows no place" in capsys.readouterr().err


def test_weather_off_keeps_the_place(tv_config):
    tv_config["current"] = {"weather": {"enabled": True, "place": "Berlin", "latitude": 52.52, "longitude": 13.41}}
    assert cli.main(["weather", "off"]) == 0
    assert tv_config["pushed"]["weather"]["enabled"] is False
    assert tv_config["pushed"]["weather"]["latitude"] == 52.52


def test_weather_status_changes_nothing(tv_config, capsys):
    assert cli.main(["weather", "status"]) == 0
    assert tv_config["pushed"] is None
    assert "No place set" in capsys.readouterr().out


@pytest.mark.parametrize(
    "argv",
    [
        ["weather", "on", "--lat", "1"],
        ["weather", "on", "--lat", "91", "--lon", "1"],
        ["weather", "off", "Berlin"],
        ["weather", "on", "Berlin", "--pick", "0"],
        ["weather", "on", "Berlin", "--celsius", "--fahrenheit"],
    ],
)
def test_bad_weather_arguments_are_rejected(argv):
    with pytest.raises(SystemExit):
        cli.main(argv)
