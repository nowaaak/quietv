package io.github.nowaaak.quietv.home

import android.app.Activity
import android.content.Intent
import android.provider.Settings
import android.view.Gravity
import android.view.View
import android.view.ViewGroup
import androidx.annotation.DrawableRes
import androidx.annotation.StringRes
import io.github.nowaaak.quietv.R
import io.github.nowaaak.quietv.firetv.HomeRedirectService
import io.github.nowaaak.quietv.ui.DropdownMenu
import io.github.nowaaak.quietv.ui.Palette

class QuickPanel(
    private val activity: Activity,
    private val root: ViewGroup,
    private val palette: Palette,
    private val accent: Int,
) {

    private class Entry(@DrawableRes val icon: Int, @StringRes val title: Int, val action: String)

    fun show(anchor: View) {
        val menu = DropdownMenu(activity, root, palette, accent)
        for (entry in ENTRIES) {
            val intent = Intent(entry.action)
            if (intent.resolveActivity(activity.packageManager) == null) continue
            menu.addRow(entry.icon, activity.getString(entry.title)) {
                if (entry.action == Settings.ACTION_SETTINGS) HomeRedirectService.passStockHomeOnce()
                AppLauncher.start(activity, intent)
            }
        }
        if (!menu.isEmpty) menu.show(anchor, Gravity.END)
    }

    private companion object {
        val ENTRIES = listOf(
            Entry(R.drawable.ic_wifi, R.string.wifi, Settings.ACTION_WIFI_SETTINGS),
            Entry(R.drawable.ic_bluetooth, R.string.bluetooth, Settings.ACTION_BLUETOOTH_SETTINGS),
            Entry(R.drawable.ic_picture, R.string.quick_picture, Settings.ACTION_DISPLAY_SETTINGS),
            Entry(R.drawable.ic_sound, R.string.quick_sound, Settings.ACTION_SOUND_SETTINGS),
            Entry(R.drawable.ic_settings, R.string.settings_tv_settings, Settings.ACTION_SETTINGS),
        )
    }
}
