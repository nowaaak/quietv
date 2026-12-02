package io.github.nowaaak.quietv.weather

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

class PlacesTest {

    @Test
    fun urlEncodesTheTownAndAsksInTheTvLanguage() {
        assertEquals(
            "https://geocoding-api.open-meteo.com/v1/search?name=Frankfurt+am+Main&count=5&language=de&format=json",
            Places.url(" Frankfurt am Main ", "de"),
        )
        assertEquals(
            "https://geocoding-api.open-meteo.com/v1/search?name=M%C3%BCnchen&count=5&language=en&format=json",
            Places.url("München", "deu"),
        )
    }

    @Test
    fun parsesMatchesRoundedToAboutOneKilometre() {
        val body = """{"results":[
            {"name":"Berlin","admin1":"Land Berlin","country":"Deutschland","latitude":52.52437,"longitude":13.41053},
            {"name":"Berlin","admin1":"Wisconsin","country":"USA","latitude":43.96804,"longitude":-88.94345},
            {"name":"Broken"}
        ]}"""
        val places = Places.parse(body)!!
        assertEquals(Place("Berlin", "Land Berlin", "Deutschland", 52.52, 13.41), places[0])
        assertEquals(-88.94, places[1].longitude, 0.0)
        assertEquals("Berlin, Wisconsin, USA", places[1].label)
        assertEquals(2, places.size)
    }

    @Test
    fun noResultsIsAnEmptyList() {
        assertEquals(emptyList<Place>(), Places.parse("""{"generationtime_ms":0.2}"""))
    }

    @Test
    fun anUnreadableAnswerIsNull() {
        assertNull(Places.parse("<html>busy</html>"))
    }

    @Test
    fun aCityStateIsNotNamedTwice() {
        assertEquals("Hamburg, Deutschland", Place("Hamburg", "Hamburg", "Deutschland", 53.55, 10.0).label)
    }
}
