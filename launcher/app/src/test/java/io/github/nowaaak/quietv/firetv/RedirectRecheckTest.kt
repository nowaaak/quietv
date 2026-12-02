package io.github.nowaaak.quietv.firetv

import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class RedirectRecheckTest {

    @Test
    fun looksAgainAtMostTwiceWhileHomeNeverCameUp() {
        val recheck = RedirectRecheck()
        recheck.redirected(now = 1000)
        assertTrue(recheck.again(homeResumedAt = 500))
        assertTrue(recheck.again(homeResumedAt = 500))
        assertFalse(recheck.again(homeResumedAt = 500))
    }

    @Test
    fun stopsOnceHomeWasResumedAfterTheRedirect() {
        val recheck = RedirectRecheck()
        recheck.redirected(now = 1000)
        assertFalse(recheck.again(homeResumedAt = 1100))
        assertFalse(recheck.again(homeResumedAt = 500))
    }

    @Test
    fun anAppOpenedFromHomeIsNotCoveredBeforeItsWindowShows() {
        val recheck = RedirectRecheck()
        recheck.redirected(now = 1000)
        val homeResumedThenPausedForTheApp = 1300L
        assertFalse(recheck.again(homeResumedAt = homeResumedThenPausedForTheApp))
    }

    @Test
    fun stopsWhenAnotherWindowCameUp() {
        val recheck = RedirectRecheck()
        recheck.redirected(now = 1000)
        recheck.otherWindowShown()
        assertFalse(recheck.again(homeResumedAt = 0))
    }

    @Test
    fun aNewRedirectStartsOverAndCancelEndsIt() {
        val recheck = RedirectRecheck()
        recheck.redirected(now = 1000)
        recheck.otherWindowShown()
        recheck.redirected(now = 2000)
        assertTrue(recheck.again(homeResumedAt = 1500))
        recheck.cancel()
        assertFalse(recheck.again(homeResumedAt = 1500))
    }

    @Test
    fun nothingHappensWithoutARedirect() {
        assertFalse(RedirectRecheck().again(homeResumedAt = -1))
    }
}
