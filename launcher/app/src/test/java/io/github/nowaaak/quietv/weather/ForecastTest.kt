package io.github.nowaaak.quietv.weather

import io.github.nowaaak.quietv.R
import io.github.nowaaak.quietv.config.WeatherConfig
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class ForecastTest {

    @Test
    fun urlRoundsThePlaceToAboutOneKilometre() {
        val url = Forecast.url(WeatherConfig(enabled = true, latitude = 52.520008, longitude = -13.404954))
        assertEquals(
            "https://api.open-meteo.com/v1/forecast?latitude=52.52&longitude=-13.40" +
                "&current=temperature_2m,weather_code,is_day",
            url,
        )
    }

    @Test
    fun urlAsksForFahrenheitWhenWanted() {
        val url = Forecast.url(WeatherConfig(latitude = 1.0, longitude = 2.0, units = WeatherConfig.FAHRENHEIT))
        assertTrue(url!!.endsWith("&temperature_unit=fahrenheit"))
    }

    @Test
    fun noUrlWithoutAPlace() {
        assertNull(Forecast.url(WeatherConfig(enabled = true)))
    }

    @Test
    fun parsesTheCurrentWeather() {
        val body = """{"latitude":52.52,"current":{"time":"2026-12-02T14:00","temperature_2m":-3.6,"weather_code":71,"is_day":0}}"""
        assertEquals(Reading(-3.6, 71, false), Forecast.parse(body))
    }

    @Test
    fun brokenAnswersGiveNothing() {
        assertNull(Forecast.parse("<html>busy</html>"))
        assertNull(Forecast.parse("""{"error":true,"reason":"Latitude must be in range"}"""))
        assertNull(Forecast.parse("""{"current":{"temperature_2m":"warm","weather_code":1}}"""))
    }

    @Test
    fun weatherCodesPickAnIcon() {
        assertEquals(R.drawable.ic_weather_sun, Forecast.icon(Reading(20.0, 0, true)))
        assertEquals(R.drawable.ic_weather_moon, Forecast.icon(Reading(20.0, 0, false)))
        assertEquals(R.drawable.ic_weather_partly_night, Forecast.icon(Reading(20.0, 2, false)))
        assertEquals(R.drawable.ic_weather_cloud, Forecast.icon(Reading(20.0, 3, true)))
        assertEquals(R.drawable.ic_weather_fog, Forecast.icon(Reading(20.0, 48, true)))
        assertEquals(R.drawable.ic_weather_rain, Forecast.icon(Reading(20.0, 81, true)))
        assertEquals(R.drawable.ic_weather_snow, Forecast.icon(Reading(-2.0, 86, true)))
        assertEquals(R.drawable.ic_weather_storm, Forecast.icon(Reading(20.0, 95, true)))
    }

    @Test
    fun asksAtMostOnceAnHour() {
        val url = "https://example/a"
        val hour = WeatherCache.INTERVAL_MS
        assertTrue(WeatherCache.isDue(10 * hour, 0L, "", url))
        assertFalse(WeatherCache.isDue(10 * hour, 10 * hour - 1, url, url))
        assertFalse(WeatherCache.isDue(10 * hour + hour - 1, 10 * hour, url, url))
        assertTrue(WeatherCache.isDue(11 * hour, 10 * hour, url, url))
    }

    @Test
    fun aNewPlaceOrAClockGoingBackAsksAgain() {
        val hour = WeatherCache.INTERVAL_MS
        assertTrue(WeatherCache.isDue(10 * hour, 10 * hour, "https://example/a", "https://example/b"))
        assertTrue(WeatherCache.isDue(5 * hour, 10 * hour, "https://example/a", "https://example/a"))
    }

    @Test
    fun oldReadingsAreHidden() {
        val hour = WeatherCache.INTERVAL_MS
        assertTrue(WeatherCache.isFresh(10 * hour, 8 * hour))
        assertFalse(WeatherCache.isFresh(10 * hour, 7 * hour - 1))
        assertFalse(WeatherCache.isFresh(10 * hour, 11 * hour))
    }
}
