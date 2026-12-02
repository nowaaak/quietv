package io.github.nowaaak.quietv.weather

import android.content.Context

class WeatherCache(context: Context) {

    private val prefs = context.applicationContext.getSharedPreferences(PREFS, Context.MODE_PRIVATE)

    fun due(now: Long, url: String): Boolean =
        isDue(now, prefs.getLong(KEY_ATTEMPT_AT, 0L), prefs.getString(KEY_ATTEMPT_URL, "").orEmpty(), url)

    fun attempted(now: Long, url: String) {
        prefs.edit().putLong(KEY_ATTEMPT_AT, now).putString(KEY_ATTEMPT_URL, url).apply()
    }

    fun save(now: Long, url: String, reading: Reading) {
        prefs.edit()
            .putLong(KEY_READ_AT, now)
            .putString(KEY_READ_URL, url)
            .putFloat(KEY_TEMPERATURE, reading.temperature.toFloat())
            .putInt(KEY_CODE, reading.code)
            .putBoolean(KEY_DAY, reading.day)
            .apply()
    }

    fun reading(now: Long, url: String): Reading? {
        if (prefs.getString(KEY_READ_URL, null) != url) return null
        if (!isFresh(now, prefs.getLong(KEY_READ_AT, 0L))) return null
        return Reading(
            temperature = prefs.getFloat(KEY_TEMPERATURE, 0f).toDouble(),
            code = prefs.getInt(KEY_CODE, 0),
            day = prefs.getBoolean(KEY_DAY, true),
        )
    }

    companion object {
        const val INTERVAL_MS = 60 * 60 * 1000L
        const val MAX_AGE_MS = 3 * INTERVAL_MS
        private const val PREFS = "weather"
        private const val KEY_ATTEMPT_AT = "attemptAt"
        private const val KEY_ATTEMPT_URL = "attemptUrl"
        private const val KEY_READ_AT = "readAt"
        private const val KEY_READ_URL = "readUrl"
        private const val KEY_TEMPERATURE = "temperature"
        private const val KEY_CODE = "code"
        private const val KEY_DAY = "day"

        fun isDue(now: Long, attemptAt: Long, attemptUrl: String, url: String): Boolean =
            url != attemptUrl || now < attemptAt || now - attemptAt >= INTERVAL_MS

        fun isFresh(now: Long, readAt: Long): Boolean = readAt in (now - MAX_AGE_MS)..now
    }
}
