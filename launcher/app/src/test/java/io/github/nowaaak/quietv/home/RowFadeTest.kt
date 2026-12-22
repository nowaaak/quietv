package io.github.nowaaak.quietv.home

import org.junit.Assert.assertEquals
import org.junit.Test

class RowFadeTest {

    @Test
    fun rowsBelowTheHeaderStayOpaque() {
        assertEquals(1f, RowFade.alpha(300f), 0f)
        assertEquals(1f, RowFade.alpha(0f), 0f)
        assertEquals(1f, RowFade.alpha(-8f), 0f)
    }

    @Test
    fun rowsAreGoneWhenTheyReachTheHeader() {
        assertEquals(0.5f, RowFade.alpha(-12f), 0f)
        assertEquals(0f, RowFade.alpha(-16f), 0f)
        assertEquals(0f, RowFade.alpha(-500f), 0f)
    }
}
