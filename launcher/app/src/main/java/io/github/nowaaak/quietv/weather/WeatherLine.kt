package io.github.nowaaak.quietv.weather

import android.app.Activity
import android.util.Log
import android.view.View
import android.widget.TextView
import io.github.nowaaak.quietv.R
import io.github.nowaaak.quietv.config.WeatherConfig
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
            val reading = OpenMeteo.get(target)?.let(Forecast::parse)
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

    private companion object {
        const val TAG = "quietv.weather"
        const val ICON_SCALE = 1.15f
        val loading = AtomicBoolean(false)
    }
}
