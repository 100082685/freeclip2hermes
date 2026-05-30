package com.freeclip2hermes.bridge.model

import org.json.JSONObject
import java.util.UUID

/**
 * Gateway API 请求体。
 */
data class CommandRequest(
    val source: String = "freeclip2",
    val text: String,
    val deviceId: String,
    val requestId: String = UUID.randomUUID().toString()
) {
    fun toJson(): JSONObject = JSONObject().apply {
        put("source", source)
        put("text", text)
        put("device_id", deviceId)
        put("request_id", requestId)
    }
}

/**
 * Gateway API 响应体。
 */
data class CommandResponse(
    val status: String,          // "done" | "pending_confirm" | "rejected"
    val taskId: String?,
    val reply: String?,
    val needConfirm: Boolean,
    val confirmCode: String?
) {
    companion object {
        fun fromJson(json: JSONObject): CommandResponse = CommandResponse(
            status = json.optString("status", ""),
            taskId = json.optString("task_id", null),
            reply = json.optString("reply", null),
            needConfirm = json.optBoolean("need_confirm", false),
            confirmCode = json.optString("confirm_code", null)
        )
    }
}

/**
 * 历史记录条目（本地展示用）。
 */
data class HistoryItem(
    val text: String,            // 用户说的内容
    val reply: String,           // Gateway/Hermes 返回
    val timestamp: Long = System.currentTimeMillis()
)
