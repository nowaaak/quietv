package io.github.nowaaak.quietv.firetv

class RedirectRecheck(private val checks: Int = CHECKS) {

    private var left = 0
    private var otherWindow = false
    private var redirectedAt = 0L

    fun redirected(now: Long) {
        left = checks
        otherWindow = false
        redirectedAt = now
    }

    fun otherWindowShown() {
        otherWindow = true
    }

    fun cancel() {
        left = 0
    }

    fun again(homeResumedAt: Long): Boolean {
        if (homeResumedAt >= redirectedAt || otherWindow || left <= 0) {
            left = 0
            return false
        }
        left--
        return true
    }

    companion object {
        const val INTERVAL_MS = 1200L
        const val CHECKS = 2
    }
}
