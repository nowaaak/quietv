package io.github.nowaaak.quietv.firetv

import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class RedirectPauseTest {

    @Test
    fun lastsForTheCurrentBoot() {
        assertTrue(RedirectPause.active(pausedBoot = 7, currentBoot = 7))
    }

    @Test
    fun endsWithTheNextBoot() {
        assertFalse(RedirectPause.active(pausedBoot = 7, currentBoot = 8))
    }

    @Test
    fun isOffWithoutAPauseOrABootCount() {
        assertFalse(RedirectPause.active(pausedBoot = -1, currentBoot = 7))
        assertFalse(RedirectPause.active(pausedBoot = -1, currentBoot = -1))
    }
}
