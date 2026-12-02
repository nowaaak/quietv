package io.github.nowaaak.quietv.weather

import android.util.Log
import java.io.IOException
import java.net.HttpURLConnection
import java.net.URL

object OpenMeteo {

    private const val TAG = "quietv.weather"
    private const val TIMEOUT_MS = 8000
    private const val BUFFER = 2048
    private const val MAX_BODY = 16 * 1024

    fun get(target: String): String? {
        val connection = try {
            URL(target).openConnection() as HttpURLConnection
        } catch (e: IOException) {
            Log.w(TAG, "cannot open the request", e)
            return null
        }
        return try {
            connection.connectTimeout = TIMEOUT_MS
            connection.readTimeout = TIMEOUT_MS
            connection.setRequestProperty("User-Agent", "quietv")
            if (connection.responseCode == HttpURLConnection.HTTP_OK) {
                readLimited(connection)
            } else {
                Log.w(TAG, "Open-Meteo answered ${connection.responseCode}")
                null
            }
        } catch (e: IOException) {
            Log.w(TAG, "request to Open-Meteo failed", e)
            null
        } finally {
            connection.disconnect()
        }
    }

    private fun readLimited(connection: HttpURLConnection): String =
        connection.inputStream.bufferedReader().use { reader ->
            val text = StringBuilder()
            val buffer = CharArray(BUFFER)
            while (text.length < MAX_BODY) {
                val read = reader.read(buffer)
                if (read < 0) break
                text.append(buffer, 0, read)
            }
            text.toString()
        }
}
