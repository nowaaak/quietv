package io.github.nowaaak.quietv.firetv

import android.content.Context
import io.github.nowaaak.quietv.config.ConfigStore

object RedirectPause {

    private const val NOT_PAUSED = -1

    fun pause(context: Context) {
        ConfigStore(context).pausedBoot = Platform.bootCount(context)
    }

    fun resume(context: Context) {
        ConfigStore(context).pausedBoot = NOT_PAUSED
    }

    fun active(context: Context): Boolean = active(ConfigStore(context).pausedBoot, Platform.bootCount(context))

    fun active(pausedBoot: Int, currentBoot: Int): Boolean = currentBoot >= 0 && pausedBoot == currentBoot
}
