package io.github.nowaaak.quietv.weather

import android.app.Activity
import android.util.Log
import android.view.View
import android.widget.TextView
import io.github.nowaaak.quietv.R
import io.github.nowaaak.quietv.config.WeatherConfig
import java.io.IOException
import java.net.HttpURLConnection
import java.net.URL
import java.text.NumberFormat
import java.util.concurrent.atomic.AtomicBoolean
import kotlin.math.roundToInt

class WeatherLine(private val activity: Activity, private val view: TextView) {

    private val cache = WeatherCache(activity)
    private var color = 0
    private var url: String? = null

    fun show(config: WeatherConfig, textColor: Int) {
        color = textColor
        val target = if (config.enabled) Forecast.url(config) else null
        url = target
        if (target == null) {
            view.visibility = View.GONE
            return
        }
        val now = System.currentTimeMillis()
        render(cache.reading(now, target))
        if (!cache.due(now, target) || !loading.compareAndSet(false, true)) return
        cache.attempted(now, target)
        Thread {
            val reading = download(target)?.let(Forecast::parse)
            if (reading == null) Log.w(TAG, "no weather from Open-Meteo")
            activity.runOnUiThread {
                loading.set(false)
                if (reading != null) {
                    cache.save(System.currentTimeMillis(), target, reading)
                    if (!activity.isDestroyed && url == target) render(reading)
                }
            }
        }.start()
    }

    private fun render(reading: Reading?) {
        if (reading == null) {
            view.visibility = View.GONE
            return
        }
        val degrees = NumberFormat.getIntegerInstance().format(reading.temperature.roundToInt())
        view.text = activity.getString(R.string.weather_temperature, degrees)
        val icon = activity.getDrawable(Forecast.icon(reading))?.mutate()
        if (icon != null) {
            val size = (view.textSize * ICON_SCALE).roundToInt()
            icon.setBounds(0, 0, size, size)
            icon.setTint(color)
        }
        view.setCompoundDrawablesRelative(icon, null, null, null)
        view.setTextColor(color)
        view.visibility = View.VISIBLE
    }

    private fun download(target: String): String? {
        val connection = try {
            URL(target).openConnection() as HttpURLConnection
        } catch (e: IOException) {
            Log.w(TAG, "cannot open the weather request", e)
            return null
        }
        return try {
            connection.connectTimeout = TIMEOUT_MS
            connection.readTimeout = TIMEOUT_MS
            connection.setRequestProperty("User-Agent", "quietv")
            if (connection.responseCode == HttpURLConnection.HTTP_OK) {
                readLimited(connection)
            } else {
                Log.w(TAG, "weather request answered ${connection.responseCode}")
                null
            }
        } catch (e: IOException) {
            Log.w(TAG, "weather request failed", e)
            null
        } finally {
            connection.disconnect()
        }
    }

    private fun readLimited(connection: HttpURLConnection): String =
        connection.inputStream.bufferedReader().use { reader ->
            val text = StringBuilder()
            val buffer = CharArray(BUFFER)
            while (text.length < MAX_BODY) {
                val read = reader.read(buffer)
                if (read < 0) break
                text.append(buffer, 0, read)
            }
            text.toString()
        }

    private companion object {
        const val TAG = "quietv.weather"
        const val ICON_SCALE = 1.15f
        const val TIMEOUT_MS = 8000
        const val BUFFER = 2048
        const val MAX_BODY = 16 * 1024
        val loading = AtomicBoolean(false)
    }
}
