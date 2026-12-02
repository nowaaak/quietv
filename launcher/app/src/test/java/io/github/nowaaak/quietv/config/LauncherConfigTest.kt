package io.github.nowaaak.quietv.config

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertThrows
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File

class LauncherConfigTest {

    @Test
    fun documentedExamplesAreValid() {
        val examples = File("../../docs/examples").listFiles { file -> file.extension == "json" }.orEmpty()
        assertTrue("no examples found", examples.isNotEmpty())
        examples.forEach { LauncherConfig.parse(it.readText()) }
    }

    @Test
    fun emptyObjectGivesDefaults() {
        assertEquals(LauncherConfig(), LauncherConfig.parse("{}"))
    }

    @Test
    fun roundTripKeepsEveryField() {
        val config = LauncherConfig(
            favorites = listOf("com.netflix.ninja", "com.google.android.youtube.tv"),
            hidden = listOf("com.mediatek.wwtv.tvcenter"),
            extraApps = listOf("com.amazon.cloud9"),
            columns = 4,
            accent = 0xFF93C5FD.toInt(),
            theme = ThemePreset.SAND,
            colors = mapOf("background" to 0xFF101820.toInt(), "textMuted" to 0xFFA0A8B0.toInt()),
            tileRadius = 6,
            wallpaper = WallpaperConfig(enabled = true, dim = 45, scene = "lake"),
            liveTvPackage = "com.mediatek.wwtv.tvcenter",
            inputsKey = true,
            homeRedirect = HomeRedirectConfig(
                enabled = false,
                stockHomePackage = "com.google.android.apps.tv.launcherx",
                classHint = "home.HomeActivity",
                showStockHomeTile = true,
            ),
            companion = CompanionConfig(CompanionMode.SEND, "192.168.1.20", 47202, "abcdefghijklmnop"),
            shortcuts = mapOf(
                "1" to "com.netflix.ninja",
                "red" to "com.google.android.youtube.tv",
                "settings" to LauncherConfig.ACTION_QUICK,
            ),
            startup = StartupConfig(input = StartupConfig.LAST_INPUT),
            order = listOf("com.google.android.youtube.tv", "com.netflix.ninja", "com.amazon.cloud9"),
            weather = WeatherConfig(true, "Berlin", 52.52, 13.41, WeatherConfig.FAHRENHEIT),
        )
        assertEquals(config, LauncherConfig.parse(config.toJson()))
    }

    @Test
    fun pushedConfigWithoutOrderKeepsTheTilesWhereTheyAre() {
        val current = listOf("tv.twitch.android.app", "com.netflix.ninja")
        val config = LauncherConfig.parsePushed("""{"columns": 6}""", current)
        assertEquals(current, config.order)
        assertEquals(6, config.columns)
    }

    @Test
    fun pushedOrderReplacesTheCurrentOne() {
        val current = listOf("tv.twitch.android.app", "com.netflix.ninja")
        assertEquals(
            listOf("com.netflix.ninja"),
            LauncherConfig.parsePushed("""{"order": ["com.netflix.ninja"]}""", current).order,
        )
        assertEquals(emptyList<String>(), LauncherConfig.parsePushed("""{"order": []}""", current).order)
    }

    @Test
    fun orderMustHoldPackageNames() {
        val error = assertThrows(InvalidConfigException::class.java) {
            LauncherConfig.parse("""{"order": ["x; reboot"]}""")
        }
        assertTrue(error.message!!.contains("order"))
    }

    @Test
    fun weatherIsOffWithoutAPlace() {
        val weather = LauncherConfig.parse("{}").weather
        assertFalse(weather.enabled)
        assertFalse(weather.hasPlace)
        assertEquals(weather, LauncherConfig.parse(LauncherConfig().toJson()).weather)
    }

    @Test
    fun weatherValuesAreChecked() {
        val error = assertThrows(InvalidConfigException::class.java) {
            LauncherConfig.parse(
                """{"weather": {"enabled": true, "latitude": 95, "units": "kelvin", "city": "x"}}""",
            )
        }
        val message = error.message.orEmpty()
        listOf(
            "unknown key 'weather.city'",
            "weather.latitude must be a number from -90 to 90",
            "weather.enabled needs weather.latitude and weather.longitude",
            "weather.units",
        ).forEach { assertTrue("missing '$it' in: $message", message.contains(it)) }
        val half = assertThrows(InvalidConfigException::class.java) {
            LauncherConfig.parse("""{"weather": {"latitude": 10}}""")
        }
        assertTrue(half.message.orEmpty().contains("go together"))
    }

    @Test
    fun duplicatePackagesAreCollapsed() {
        val config = LauncherConfig.parse("""{"favorites": ["com.a.b", "com.a.b", "com.c.d"]}""")
        assertEquals(listOf("com.a.b", "com.c.d"), config.favorites)
    }

    @Test
    fun invalidValuesAreAllReported() {
        val error = assertThrows(InvalidConfigException::class.java) {
            LauncherConfig.parse(
                """{"columns": 12, "accent": "green", "theme": "blue", "dock": [], "favorites": ["x; reboot"],
                   "inputsKey": "yes"}""",
            )
        }
        val message = error.message.orEmpty()
        listOf("columns", "accent", "theme", "unknown key 'dock'", "favorites", "inputsKey").forEach {
            assertTrue("missing '$it' in: $message", message.contains(it))
        }
    }

    @Test
    fun legacyThemeNamesStillWork() {
        assertEquals(ThemePreset.GRAPHITE, LauncherConfig.parse("""{"theme": "dark"}""").theme)
        assertEquals(ThemePreset.SAND, LauncherConfig.parse("""{"theme": "light"}""").theme)
        assertEquals(ThemePreset.SAND, LauncherConfig.parse("""{"theme": "paper"}""").theme)
        assertEquals(ThemePreset.GRAPHITE, LauncherConfig.parse("""{"theme": "midnight"}""").theme)
    }

    @Test
    fun appearanceValuesAreChecked() {
        val error = assertThrows(InvalidConfigException::class.java) {
            LauncherConfig.parse(
                """{"colors": {"text": "white", "glow": "#FFFFFF"}, "tileRadius": 40,
                   "wallpaper": {"enabled": "yes", "dim": 95, "blur": 3, "scene": "moon"}}""",
            )
        }
        val message = error.message.orEmpty()
        listOf("colors.text", "unknown key 'colors.glow'", "tileRadius", "wallpaper.enabled", "wallpaper.dim",
            "unknown key 'wallpaper.blur'", "wallpaper.scene").forEach {
            assertTrue("missing '$it' in: $message", message.contains(it))
        }
    }

    @Test
    fun legacyFireTvKeyIsRead() {
        val config = LauncherConfig.parse(
            """{"fireTv": {"redirectHome": false, "stockHomePackage": "com.amazon.tv.launcher",
               "stockHomeClassHint": "Home", "showStockHomeTile": true}}""",
        )
        assertEquals(HomeRedirectConfig(false, "com.amazon.tv.launcher", "Home", true), config.homeRedirect)
        assertFalse(config.toJson().contains("fireTv"))
        assertThrows(InvalidConfigException::class.java) {
            LauncherConfig.parse("""{"fireTv": {}, "homeRedirect": {}}""")
        }
        assertThrows(InvalidConfigException::class.java) {
            LauncherConfig.parse("""{"fireTv": {"redirect": true}}""")
        }
    }

    @Test
    fun shortcutsAndStartupAreChecked() {
        val error = assertThrows(InvalidConfigException::class.java) {
            LauncherConfig.parse(
                """{"shortcuts": {"dpad_up": "com.a.b", "2": "nope", "3": "quietv:reboot"},
                   "startup": {"app": "com.a.b", "input": "last", "boot": 1}}""",
            )
        }
        val message = error.message.orEmpty()
        listOf("'dpad_up' is not a key", "shortcuts.2", "shortcuts.3", "either app or input", "startup.boot").forEach {
            assertTrue("missing '$it' in: $message", message.contains(it))
        }
        val ok = LauncherConfig.parse(
            """{"startup": {"input": "com.mediatek.tvinput/.hdmi.HDMIInputService/HW5"}}""",
        )
        assertEquals("com.mediatek.tvinput/.hdmi.HDMIInputService/HW5", ok.startup.input)
    }

    @Test
    fun namedKeysAndActionsCanBeShortcuts() {
        val config = LauncherConfig.parse(
            """{"shortcuts": {"settings": "quietv:quick", "tv_input": "quietv:inputs", "f1": "com.a.b"}}""",
        )
        assertEquals(
            mapOf("settings" to "quietv:quick", "tv_input" to "quietv:inputs", "f1" to "com.a.b"),
            config.shortcuts,
        )
    }

    @Test
    fun companionNeedsAToken() {
        assertThrows(InvalidConfigException::class.java) {
            LauncherConfig.parse("""{"companion": {"mode": "receive", "token": "short"}}""")
        }
        assertThrows(InvalidConfigException::class.java) {
            LauncherConfig.parse("""{"companion": {"mode": "send", "token": "abcdefghijklmnop"}}""")
        }
        val ok = LauncherConfig.parse("""{"companion": {"mode": "receive", "token": "abcdefghijklmnop"}}""")
        assertEquals(CompanionMode.RECEIVE, ok.companion.mode)
    }

    @Test
    fun notJsonIsRejected() {
        assertThrows(InvalidConfigException::class.java) { LauncherConfig.parse("columns=5") }
    }

    @Test
    fun colorsParseAndFormat() {
        assertEquals(0xFF6EE7B7.toInt(), LauncherConfig.parseColor("#6ee7b7"))
        assertEquals("#6EE7B7", LauncherConfig.formatColor(LauncherConfig.DEFAULT_ACCENT))
        assertNull(LauncherConfig.parseColor("#6EE7B"))
    }

    @Test
    fun packageNames() {
        assertTrue(LauncherConfig.isPackageName("com.netflix.ninja"))
        assertFalse(LauncherConfig.isPackageName("netflix"))
        assertFalse(LauncherConfig.isPackageName("com.a;rm -rf"))
    }
}
