package io.github.nowaaak.quietv.weather

import io.github.nowaaak.quietv.config.WeatherConfig
import org.json.JSONException
import org.json.JSONObject
import java.net.URLEncoder
import kotlin.math.roundToLong

data class Place(
    val name: String,
    val region: String,
    val country: String,
    val latitude: Double,
    val longitude: Double,
) {
    val label: String get() = listOf(name, region, country).filter { it.isNotEmpty() }.distinct().joinToString(", ")
}

object Places {

    private const val ENDPOINT = "https://geocoding-api.open-meteo.com/v1/search"
    private const val MATCHES = 5

    fun url(name: String, language: String): String {
        val lang = language.lowercase().takeIf { it.length == 2 && it.all(Char::isLetter) } ?: "en"
        return "$ENDPOINT?name=${URLEncoder.encode(name.trim(), "UTF-8")}&count=$MATCHES&language=$lang&format=json"
    }

    fun parse(body: String): List<Place>? {
        val results = try {
            JSONObject(body).optJSONArray("results") ?: return emptyList()
        } catch (e: JSONException) {
            return null
        }
        return (0 until results.length()).mapNotNull { index ->
            val item = results.optJSONObject(index) ?: return@mapNotNull null
            val name = item.optString("name").take(WeatherConfig.MAX_PLACE_LENGTH)
            val latitude = item.optDouble("latitude")
            val longitude = item.optDouble("longitude")
            if (name.isEmpty() || latitude.isNaN() || longitude.isNaN()) return@mapNotNull null
            Place(name, item.optString("admin1"), item.optString("country"), round(latitude), round(longitude))
        }
    }

    private fun round(value: Double): Double = (value * 100).roundToLong() / 100.0
}
