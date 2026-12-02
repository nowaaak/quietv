package io.github.nowaaak.quietv.settings

import android.app.Activity
import android.content.res.ColorStateList
import android.text.InputType
import android.util.TypedValue
import android.view.KeyEvent
import android.view.View
import android.view.ViewGroup
import android.view.inputmethod.EditorInfo
import android.view.inputmethod.InputMethodManager
import android.widget.EditText
import android.widget.LinearLayout
import android.widget.TextView
import io.github.nowaaak.quietv.R
import io.github.nowaaak.quietv.config.WeatherConfig
import io.github.nowaaak.quietv.ui.Palette
import io.github.nowaaak.quietv.ui.ThemeColors
import io.github.nowaaak.quietv.weather.OpenMeteo
import io.github.nowaaak.quietv.weather.Place
import io.github.nowaaak.quietv.weather.Places
import java.util.Locale

class WeatherPicker(
    private val activity: Activity,
    private val palette: Palette,
    private val weather: WeatherConfig,
    private val onPick: (WeatherConfig) -> Unit,
) {

    private val density = activity.resources.displayMetrics.density
    private var searching = 0

    fun show(anchor: View) {
        val sheet = PickerSheet(
            activity, palette,
            activity.getString(R.string.settings_weather),
            activity.getString(R.string.settings_weather_privacy),
        )
        val column = LinearLayout(activity).apply { orientation = LinearLayout.VERTICAL }
        val width = (WIDTH_DP * density).toInt()
        val toggle = if (weather.hasPlace) {
            val state = activity.getString(if (weather.enabled) R.string.on else R.string.off)
            row(column, activity.getString(R.string.settings_weather_show, weather.place.ifEmpty { coordinates() }), state) {
                sheet.dismiss()
                onPick(weather.copy(enabled = !weather.enabled))
            }
        } else {
            null
        }
        val query = searchField()
        column.addView(query, LinearLayout.LayoutParams(width, (FIELD_HEIGHT_DP * density).toInt()).apply {
            topMargin = if (toggle == null) 0 else (GAP_DP * density).toInt()
        })
        val status = TextView(activity).apply {
            setTextColor(palette.textMuted)
            setTextSize(TypedValue.COMPLEX_UNIT_SP, STATUS_SP)
            typeface = activity.resources.getFont(R.font.geist)
            visibility = View.GONE
        }
        column.addView(status, LinearLayout.LayoutParams(width, ViewGroup.LayoutParams.WRAP_CONTENT).apply {
            topMargin = (GAP_DP * density).toInt()
        })
        val results = LinearLayout(activity).apply { orientation = LinearLayout.VERTICAL }
        column.addView(results, LinearLayout.LayoutParams(width, ViewGroup.LayoutParams.WRAP_CONTENT).apply {
            topMargin = (GAP_DP * density / 2).toInt()
        })
        query.setOnEditorActionListener { _, action, event ->
            val enter = event?.keyCode == KeyEvent.KEYCODE_ENTER && event.action == KeyEvent.ACTION_DOWN
            if (action != EditorInfo.IME_ACTION_SEARCH && action != EditorInfo.IME_ACTION_DONE && !enter) {
                return@setOnEditorActionListener false
            }
            val name = query.text.toString().trim()
            if (name.isNotEmpty()) {
                activity.getSystemService(InputMethodManager::class.java)?.hideSoftInputFromWindow(query.windowToken, 0)
                search(name, status, results, sheet)
            }
            true
        }
        sheet.content.addView(column)
        sheet.show(anchor, toggle ?: query)
    }

    private fun search(name: String, status: TextView, results: LinearLayout, sheet: PickerSheet) {
        val ticket = ++searching
        results.removeAllViews()
        status.visibility = View.VISIBLE
        status.setText(R.string.weather_searching)
        val url = Places.url(name, Locale.getDefault().language)
        Thread {
            val places = OpenMeteo.get(url)?.let(Places::parse)
            activity.runOnUiThread {
                if (activity.isDestroyed || ticket != searching) return@runOnUiThread
                show(places, status, results, sheet)
            }
        }.start()
    }

    private fun show(places: List<Place>?, status: TextView, results: LinearLayout, sheet: PickerSheet) {
        when {
            places == null -> status.setText(R.string.weather_unreachable)
            places.isEmpty() -> status.setText(R.string.weather_no_place)
            else -> {
                status.visibility = View.GONE
                val rows = places.map { place ->
                    row(results, place.label, null) {
                        sheet.dismiss()
                        onPick(
                            weather.copy(
                                enabled = true,
                                place = place.name,
                                latitude = place.latitude,
                                longitude = place.longitude,
                            ),
                        )
                    }
                }
                rows.first().requestFocus()
            }
        }
    }

    private fun searchField(): EditText = EditText(activity).apply {
        setHint(R.string.weather_place_hint)
        inputType = InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_FLAG_CAP_WORDS
        imeOptions = EditorInfo.IME_ACTION_SEARCH or EditorInfo.IME_FLAG_NO_EXTRACT_UI
        isSingleLine = true
        importantForAutofill = View.IMPORTANT_FOR_AUTOFILL_NO
        setTextSize(TypedValue.COMPLEX_UNIT_SP, FIELD_SP)
        typeface = activity.resources.getFont(R.font.geist)
        val padding = (FIELD_PADDING_DP * density).toInt()
        setPadding(padding, 0, padding, 0)
        setTextColor(palette.text)
        setHintTextColor(palette.textMuted)
        setBackgroundResource(R.drawable.row_bg)
        if (palette.glass) {
            backgroundTintList = null
            background = ThemeColors.edged(palette, FIELD_RADIUS_DP * density, density.toInt().coerceAtLeast(1))
        } else {
            backgroundTintList = ColorStateList.valueOf(palette.surface)
        }
    }

    private fun row(parent: LinearLayout, title: String, value: String?, action: () -> Unit): View {
        val view = activity.layoutInflater.inflate(R.layout.item_setting, parent, false)
        view.backgroundTintList = ThemeColors.rowBackground(palette)
        view.findViewById<TextView>(R.id.title).apply {
            text = title
            setTextColor(ThemeColors.pillContent(palette))
        }
        view.findViewById<TextView>(R.id.value).apply {
            setTextColor(ThemeColors.pillContentDim(palette))
            if (value == null) visibility = View.GONE else text = value
        }
        view.findViewById<View>(R.id.swatch).visibility = View.GONE
        view.setOnClickListener { action() }
        parent.addView(view, LinearLayout.LayoutParams((WIDTH_DP * density).toInt(), ViewGroup.LayoutParams.WRAP_CONTENT))
        return view
    }

    private fun coordinates(): String =
        String.format(Locale.ROOT, "%.2f, %.2f", weather.latitude, weather.longitude)

    private companion object {
        const val WIDTH_DP = 520f
        const val FIELD_HEIGHT_DP = 56f
        const val FIELD_PADDING_DP = 20f
        const val FIELD_RADIUS_DP = 16f
        const val FIELD_SP = 18f
        const val STATUS_SP = 15f
        const val GAP_DP = 14f
    }
}
