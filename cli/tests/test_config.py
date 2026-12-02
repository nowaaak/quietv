import base64
import json

import pytest

from quietv import config
from quietv.config import ConfigError

EXAMPLE = {
    "version": 1,
    "favorites": ["com.netflix.ninja", "com.google.android.youtube.tv"],
    "hidden": ["com.mediatek.wwtv.tvcenter"],
    "columns": 5,
    "accent": "#6EE7B7",
    "theme": "dark",
    "liveTvPackage": "com.mediatek.wwtv.tvcenter",
    "inputsKey": True,
    "homeRedirect": {"enabled": True, "stockHomePackage": "com.amazon.tv.launcher"},
    "companion": {"mode": "off"},
    "order": ["com.google.android.youtube.tv", "com.netflix.ninja"],
}


def test_examples_in_the_repo_are_valid(repo_root):
    files = sorted((repo_root / "docs" / "examples").glob("*.json"))
    assert files
    for path in files:
        assert config.validate(json.loads(path.read_text(encoding="utf-8"))) == [], path.name


def test_valid_config_has_no_problems():
    assert config.validate(EXAMPLE) == []
    assert config.validate({}) == []
    appearance = {
        "theme": "graphite",
        "colors": {"background": "#000000", "textMuted": "#A1A1A8"},
        "tileRadius": 0,
        "wallpaper": {"enabled": True, "dim": 80, "scene": "forest"},
    }
    assert config.validate({**EXAMPLE, **appearance}) == []
    comfort = {
        "shortcuts": {"1": "com.netflix.ninja", "red": "com.google.android.youtube.tv"},
        "startup": {"input": "com.mediatek.tvinput/.hdmi.HDMIInputService/HW5"},
    }
    assert config.validate({**EXAMPLE, **comfort}) == []
    assert config.validate({"startup": {"input": "last"}}) == []


@pytest.mark.parametrize(
    ("patch", "message"),
    [
        ({"columns": 12}, "columns"),
        ({"columns": True}, "columns"),
        ({"accent": "green"}, "accent"),
        ({"theme": "blue"}, "theme"),
        ({"favorites": ["not a package"]}, "favorites"),
        ({"order": ["x; reboot"]}, "order"),
        ({"order": "com.netflix.ninja"}, "order"),
        ({"dock": []}, "unknown key 'dock'"),
        ({"companion": {"mode": "receive", "token": "short"}}, "token"),
        ({"companion": {"mode": "send", "token": "x" * 16}}, "companion.host"),
        ({"homeRedirect": {"enabled": "yes"}}, "homeRedirect.enabled"),
        ({"homeRedirect": {"redirectHome": True}}, "homeRedirect: unknown key 'redirectHome'"),
        ({"fireTv": {}, "homeRedirect": {}}, "not the old fireTv key"),
        ({"colors": {"text": "white"}}, "colors.text"),
        ({"colors": {"glow": "#FFFFFF"}}, "colors: unknown key 'glow'"),
        ({"colors": []}, "colors must be an object"),
        ({"tileRadius": 30}, "tileRadius"),
        ({"tileRadius": False}, "tileRadius"),
        ({"wallpaper": {"enabled": "yes"}}, "wallpaper.enabled"),
        ({"wallpaper": {"dim": 90}}, "wallpaper.dim"),
        ({"wallpaper": {"blur": 3}}, "wallpaper: unknown key 'blur'"),
        ({"wallpaper": {"scene": "moon"}}, "wallpaper.scene"),
        ({"shortcuts": {"dpad_up": "com.a.b"}}, "'dpad_up' is not a key quietv can use"),
        ({"shortcuts": {"Settings": "com.a.b"}}, "'Settings' is not a key quietv can use"),
        ({"shortcuts": {"1": "nope"}}, "shortcuts.1"),
        ({"shortcuts": {"2": "quietv:reboot"}}, "shortcuts.2"),
        ({"startup": {"app": "com.a.b", "input": "last"}}, "either app or input"),
        ({"startup": {"input": "bad id!"}}, "startup.input"),
        ({"startup": {"boot": 1}}, "startup: unknown key 'boot'"),
        ({"inputsKey": "yes"}, "inputsKey"),
    ],
)
def test_invalid_values_are_reported(patch, message):
    problems = config.validate({**EXAMPLE, **patch})
    assert any(message in p for p in problems), problems


def test_legacy_fire_tv_key_is_still_valid():
    legacy = {"fireTv": {"redirectHome": False, "stockHomeClassHint": "Home", "showStockHomeTile": True}}
    assert config.validate(legacy) == []
    assert config.home_redirect(legacy) == {"enabled": False, "classHint": "Home", "showStockHomeTile": True}
    assert any("homeRedirect.enabled" in p for p in config.validate({"fireTv": {"redirectHome": "yes"}}))


def test_push_sends_base64_json_to_the_receiver(fake_tv):
    tv = fake_tv({"am broadcast": "Broadcasting: Intent { }\nBroadcast completed: result=-1\n"})
    config.push(tv, EXAMPLE)
    command = tv.commands[0]
    assert f"-n {config.RECEIVER}" in command
    payload = command.split("--es config ")[1].strip("'")
    assert json.loads(base64.b64decode(payload)) == EXAMPLE


def test_push_reports_rejection(fake_tv):
    tv = fake_tv({"am broadcast": 'Broadcast completed: result=0, data="bad accent"\n'})
    with pytest.raises(ConfigError, match="bad accent"):
        config.push(tv, EXAMPLE)


def test_push_refuses_invalid_config_without_touching_the_tv(fake_tv):
    tv = fake_tv()
    with pytest.raises(ConfigError, match="columns"):
        config.push(tv, {"columns": 99})
    assert tv.commands == []


def test_pull_decodes_the_reply(fake_tv):
    payload = base64.b64encode(json.dumps(EXAMPLE).encode()).decode()
    tv = fake_tv({"am broadcast": f'Broadcast completed: result=-1, data="{payload}"\n'})
    assert config.pull(tv) == EXAMPLE


def test_pull_without_launcher_fails(fake_tv):
    tv = fake_tv({"am broadcast": "Broadcast completed: result=0\n"})
    with pytest.raises(ConfigError, match="installed"):
        config.pull(tv)


def test_named_keys_and_actions_are_valid_shortcuts():
    shortcuts = {"settings": "quietv:quick", "tv_input": "quietv:inputs", "f1": "com.a.b"}
    assert config.validate({**EXAMPLE, "shortcuts": shortcuts}) == []


POLICY = """    mGlobalKeyManager={
      KEYCODE_SETTINGS=com.mediatek.tv.service/com.mediatek.hotkey.dispatcher.GlobalKeyReceiver,dispatchWhenNonInteractive=false
      KEYCODE_TV_INPUT=com.mediatek.wwtv.tvcenter/com.mediatek.wwtv.tvcenter.util.BootBroadcastReceiver,dispatchWhenNonInteractive=false
      KEYCODE_PROG_RED=com.example.tv/.RedKey,dispatchWhenNonInteractive=false
    }
"""


def test_global_keys_are_read_from_the_window_policy(fake_tv):
    keys = config.global_keys(fake_tv({"dumpsys window policy": POLICY}))
    assert keys["settings"] == "com.mediatek.tv.service/com.mediatek.hotkey.dispatcher.GlobalKeyReceiver"
    assert set(keys) == {"settings", "tv_input", "prog_red"}


def test_shortcuts_on_global_keys_are_named():
    keys = {"settings": "com.a/.B", "prog_red": "com.c/.D"}
    shortcuts = {"settings": "quietv:quick", "red": "com.a.b", "green": "com.a.b", "guide": "com.a.b"}
    warnings = config.unreachable_shortcuts({"shortcuts": shortcuts}, keys)
    assert [w.split(":")[0] for w in warnings] == ["shortcuts.red", "shortcuts.settings"]
    assert config.unreachable_shortcuts({}, keys) == []
