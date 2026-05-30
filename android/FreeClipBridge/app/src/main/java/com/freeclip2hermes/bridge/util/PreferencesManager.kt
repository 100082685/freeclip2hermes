package com.freeclip2hermes.bridge.util

import android.content.Context
import android.content.SharedPreferences
import com.freeclip2hermes.bridge.model.HistoryItem
import org.json.JSONArray
import org.json.JSONObject

/**
 * SharedPreferences 封装 — 管理 Gateway URL、Token 和历史记录。
 */
class PreferencesManager(context: Context) {

    private val prefs: SharedPreferences =
        context.getSharedPreferences("freeclip_prefs", Context.MODE_PRIVATE)

    companion object {
        private const val KEY_GATEWAY_URL = "gateway_url"
        private const val KEY_GATEWAY_TOKEN = "gateway_token"
        private const val KEY_DEVICE_ID = "device_id"
        private const val KEY_HISTORY = "history"

        const val DEFAULT_URL = "http://10.0.2.2:8000"  // 模拟器 localhost
        const val DEFAULT_TOKEN = "dev-token-freeclip2hermes-2026"
    }

    var gatewayUrl: String
        get() = prefs.getString(KEY_GATEWAY_URL, DEFAULT_URL) ?: DEFAULT_URL
        set(value) = prefs.edit().putString(KEY_GATEWAY_URL, value).apply()

    var gatewayToken: String
        get() = prefs.getString(KEY_GATEWAY_TOKEN, DEFAULT_TOKEN) ?: DEFAULT_TOKEN
        set(value) = prefs.edit().putString(KEY_GATEWAY_TOKEN, value).apply()

    val deviceId: String
        get() {
            var id = prefs.getString(KEY_DEVICE_ID, null)
            if (id == null) {
                id = "android_${java.util.UUID.randomUUID().toString().take(8)}"
                prefs.edit().putString(KEY_DEVICE_ID, id).apply()
            }
            return id
        }

    fun addHistory(text: String, reply: String) {
        val arr = getHistoryJson()
        arr.put(JSONObject().apply {
            put("text", text)
            put("reply", reply)
            put("timestamp", System.currentTimeMillis())
        })
        // 只保留最近 50 条
        while (arr.length() > 50) arr.remove(0)
        prefs.edit().putString(KEY_HISTORY, arr.toString()).apply()
    }

    fun getHistory(): List<HistoryItem> {
        val arr = getHistoryJson()
        val list = mutableListOf<HistoryItem>()
        for (i in (arr.length() - 1) downTo 0) {  // 最新在前
            val obj = arr.getJSONObject(i)
            list.add(HistoryItem(
                text = obj.getString("text"),
                reply = obj.getString("reply"),
                timestamp = obj.getLong("timestamp")
            ))
        }
        return list
    }

    private fun getHistoryJson(): JSONArray {
        val raw = prefs.getString(KEY_HISTORY, "[]") ?: "[]"
        return try { JSONArray(raw) } catch (_: Exception) { JSONArray() }
    }
}
