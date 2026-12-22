package io.github.nowaaak.quietv.home

object RowFade {

    private const val START_DP = -8f
    private const val END_DP = -16f

    fun alpha(topDp: Float): Float = ((topDp - END_DP) / (START_DP - END_DP)).coerceIn(0f, 1f)
}
