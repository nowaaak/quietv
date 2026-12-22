package io.github.nowaaak.quietv.config

import android.content.Context
import android.content.SharedPreferences
import android.util.Log

class ConfigStore(context: Context) {

    private val prefs: SharedPreferences =
        context.applicationContext.getSharedPreferences(PREFS, Context.MODE_PRIVATE)

    fun load(): LauncherConfig {
        val raw = prefs.getString(KEY_CONFIG, null)
        val config = if (raw == null) {
            LauncherConfig()
        } else {
            try {
                LauncherConfig.parse(raw)
            } catch (e: InvalidConfigException) {
                Log.w(TAG, "stored config is invalid, using defaults: ${e.message}")
                LauncherConfig()
            }
        }
        val legacyOrder = prefs.getString(KEY_LEGACY_ORDER, "").orEmpty().split(',').filter { it.isNotEmpty() }
        return if (config.order.isEmpty() && legacyOrder.isNotEmpty()) config.copy(order = legacyOrder) else config
    }

    fun save(config: LauncherConfig) {
        prefs.edit().putString(KEY_CONFIG, config.toJson()).remove(KEY_LEGACY_ORDER).apply()
    }

    fun update(change: (LauncherConfig) -> LauncherConfig) {
        save(change(load()))
    }

    var tileOrder: List<String>
        get() = load().order
        set(value) {
            update { it.copy(order = value) }
        }

    var lastInput: String
        get() = prefs.getString(KEY_LAST_INPUT, "").orEmpty()
        set(value) {
            prefs.edit().putString(KEY_LAST_INPUT, value).apply()
        }

    var startupBoot: Int
        get() = prefs.getInt(KEY_STARTUP_BOOT, -1)
        set(value) {
            prefs.edit().putInt(KEY_STARTUP_BOOT, value).apply()
        }

    var pausedBoot: Int
        get() = prefs.getInt(KEY_PAUSED_BOOT, -1)
        set(value) {
            prefs.edit().putInt(KEY_PAUSED_BOOT, value).apply()
        }

    var redirectWanted: Boolean
        get() = prefs.getBoolean(KEY_REDIRECT_WANTED, false)
        set(value) {
            prefs.edit().putBoolean(KEY_REDIRECT_WANTED, value).apply()
        }

    fun register(listener: SharedPreferences.OnSharedPreferenceChangeListener) {
        prefs.registerOnSharedPreferenceChangeListener(listener)
    }

    fun unregister(listener: SharedPreferences.OnSharedPreferenceChangeListener) {
        prefs.unregisterOnSharedPreferenceChangeListener(listener)
    }

    private companion object {
        const val TAG = "ConfigStore"
        const val PREFS = "quietv"
        const val KEY_CONFIG = "config"
        const val KEY_LEGACY_ORDER = "order"
        const val KEY_LAST_INPUT = "lastInput"
        const val KEY_STARTUP_BOOT = "startupBoot"
        const val KEY_PAUSED_BOOT = "pausedBoot"
        const val KEY_REDIRECT_WANTED = "redirectWanted"
    }
}
