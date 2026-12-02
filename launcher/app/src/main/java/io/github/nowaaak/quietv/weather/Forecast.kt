package io.github.nowaaak.quietv.weather

import androidx.annotation.DrawableRes
import io.github.nowaaak.quietv.R
import io.github.nowaaak.quietv.config.WeatherConfig
import org.json.JSONException
import org.json.JSONObject
import java.util.Locale

data class Reading(val temperature: Double, val code: Int, val day: Boolean)

object Forecast {

    private const val ENDPOINT = "https://api.open-meteo.com/v1/forecast"

    fun url(config: WeatherConfig): String? {
        val latitude = config.latitude ?: return null
        val longitude = config.longitude ?: return null
        val unit = if (config.units == WeatherConfig.FAHRENHEIT) "&temperature_unit=fahrenheit" else ""
        return String.format(
            Locale.ROOT,
            "%s?latitude=%.2f&longitude=%.2f&current=temperature_2m,weather_code,is_day%s",
            ENDPOINT,
            latitude,
            longitude,
            unit,
        )
    }

    fun parse(body: String): Reading? = try {
        val current = JSONObject(body).getJSONObject("current")
        Reading(
            temperature = current.getDouble("temperature_2m"),
            code = current.getInt("weather_code"),
            day = current.optInt("is_day", 1) == 1,
        )
    } catch (e: JSONException) {
        null
    }

    @DrawableRes
    fun icon(reading: Reading): Int = when (reading.code) {
        0 -> if (reading.day) R.drawable.ic_weather_sun else R.drawable.ic_weather_moon
        1, 2 -> if (reading.day) R.drawable.ic_weather_partly_day else R.drawable.ic_weather_partly_night
        45, 48 -> R.drawable.ic_weather_fog
        in 51..67, in 80..82 -> R.drawable.ic_weather_rain
        in 71..77, 85, 86 -> R.drawable.ic_weather_snow
        in 95..99 -> R.drawable.ic_weather_storm
        else -> R.drawable.ic_weather_cloud
    }
}
