package io.github.nowaaak.quietv.home

import android.content.Context
import android.view.KeyEvent
import io.github.nowaaak.quietv.R
import io.github.nowaaak.quietv.config.LauncherConfig

object Shortcuts {

    private val COLOURS = mapOf(
        KeyEvent.KEYCODE_PROG_RED to "red",
        KeyEvent.KEYCODE_PROG_GREEN to "green",
        KeyEvent.KEYCODE_PROG_YELLOW to "yellow",
        KeyEvent.KEYCODE_PROG_BLUE to "blue",
    )
    private const val PREFIX = "KEYCODE_"

    fun keyName(keyCode: Int, codeName: (Int) -> String = KeyEvent::keyCodeToString): String? = when (keyCode) {
        in KeyEvent.KEYCODE_0..KeyEvent.KEYCODE_9 -> (keyCode - KeyEvent.KEYCODE_0).toString()
        in KeyEvent.KEYCODE_NUMPAD_0..KeyEvent.KEYCODE_NUMPAD_9 -> (keyCode - KeyEvent.KEYCODE_NUMPAD_0).toString()
        else -> COLOURS[keyCode] ?: named(codeName(keyCode))
    }

    fun named(codeName: String): String? {
        if (!codeName.startsWith(PREFIX)) return null
        val name = codeName.removePrefix(PREFIX).lowercase()
        return name.takeIf { LauncherConfig.isShortcutKey(it) && it !in LauncherConfig.SHORTCUT_KEYS }
    }

    fun order(keys: Collection<String>): List<String> =
        LauncherConfig.SHORTCUT_KEYS.filter { it in keys } + keys.filter { it !in LauncherConfig.SHORTCUT_KEYS }.sorted()

    fun label(context: Context, key: String): String = when (key) {
        "red" -> context.getString(R.string.key_red)
        "green" -> context.getString(R.string.key_green)
        "yellow" -> context.getString(R.string.key_yellow)
        "blue" -> context.getString(R.string.key_blue)
        else -> context.getString(R.string.key_number, key.uppercase().replace('_', ' '))
    }

    fun targetLabel(context: Context, target: String, appLabel: (String) -> String): String = when (target) {
        LauncherConfig.ACTION_INPUTS -> context.getString(R.string.inputs)
        LauncherConfig.ACTION_SEARCH -> context.getString(R.string.search)
        LauncherConfig.ACTION_SETTINGS -> context.getString(R.string.settings)
        LauncherConfig.ACTION_QUICK -> context.getString(R.string.quick_settings)
        else -> appLabel(target)
    }
}
