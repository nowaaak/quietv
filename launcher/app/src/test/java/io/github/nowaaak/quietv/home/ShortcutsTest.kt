package io.github.nowaaak.quietv.home

import android.view.KeyEvent
import io.github.nowaaak.quietv.config.LauncherConfig
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class ShortcutsTest {

    @Test
    fun numberAndColourKeysHaveNames() {
        assertEquals("0", Shortcuts.keyName(KeyEvent.KEYCODE_0))
        assertEquals("9", Shortcuts.keyName(KeyEvent.KEYCODE_9))
        assertEquals("5", Shortcuts.keyName(KeyEvent.KEYCODE_NUMPAD_5))
        assertEquals("red", Shortcuts.keyName(KeyEvent.KEYCODE_PROG_RED))
        assertEquals("blue", Shortcuts.keyName(KeyEvent.KEYCODE_PROG_BLUE))
    }

    @Test
    fun navigationAndVolumeKeysAreNotShortcuts() {
        val names = mapOf(
            KeyEvent.KEYCODE_DPAD_UP to "KEYCODE_DPAD_UP",
            KeyEvent.KEYCODE_DPAD_CENTER to "KEYCODE_DPAD_CENTER",
            KeyEvent.KEYCODE_BACK to "KEYCODE_BACK",
            KeyEvent.KEYCODE_HOME to "KEYCODE_HOME",
            KeyEvent.KEYCODE_VOLUME_UP to "KEYCODE_VOLUME_UP",
            KeyEvent.KEYCODE_POWER to "KEYCODE_POWER",
        )
        names.forEach { (code, name) -> assertNull(name, Shortcuts.keyName(code) { name }) }
    }

    @Test
    fun otherNamedKeysAreShortcuts() {
        assertEquals("settings", Shortcuts.keyName(KeyEvent.KEYCODE_SETTINGS) { "KEYCODE_SETTINGS" })
        assertEquals("tv_input", Shortcuts.keyName(KeyEvent.KEYCODE_TV_INPUT) { "KEYCODE_TV_INPUT" })
        assertEquals("f1", Shortcuts.named("KEYCODE_F1"))
    }

    @Test
    fun unnamedCodesAreIgnored() {
        assertNull(Shortcuts.named("1234"))
        assertNull(Shortcuts.named("KEYCODE_UNKNOWN"))
    }

    @Test
    fun numberAndColourKeysComeFirst() {
        assertEquals(
            listOf("1", "9", "red", "blue", "guide", "settings"),
            Shortcuts.order(listOf("settings", "blue", "9", "guide", "red", "1")),
        )
    }

    @Test
    fun everyNameIsAValidConfigKey() {
        val codes = (KeyEvent.KEYCODE_0..KeyEvent.KEYCODE_9) + listOf(
            KeyEvent.KEYCODE_PROG_RED,
            KeyEvent.KEYCODE_PROG_GREEN,
            KeyEvent.KEYCODE_PROG_YELLOW,
            KeyEvent.KEYCODE_PROG_BLUE,
        )
        codes.forEach { assertTrue(Shortcuts.keyName(it) in LauncherConfig.SHORTCUT_KEYS) }
    }
}
