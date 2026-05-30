package com.freeclip2hermes.bridge.network

import com.freeclip2hermes.bridge.model.CommandRequest
import com.freeclip2hermes.bridge.model.CommandResponse
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import java.io.IOException
import java.util.concurrent.TimeUnit

/**
 * Gateway HTTP 客户端 — 单例，上传指令到云端 Gateway。
 */
object GatewayClient {

    private val JSON_MEDIA = "application/json; charset=utf-8".toMediaType()

    private val client = OkHttpClient.Builder()
        .connectTimeout(10, TimeUnit.SECONDS)
        .readTimeout(30, TimeUnit.SECONDS)
        .build()

    /**
     * 提交语音指令到 Gateway。
     * @param gatewayUrl Gateway 地址（含 /v1/commands）
     * @param token Bearer Token
     * @param request 指令请求
     * @return CommandResponse 或 null（网络错误时）
     */
    suspend fun submitCommand(
        gatewayUrl: String,
        token: String,
        request: CommandRequest
    ): CommandResponse? = withContext(Dispatchers.IO) {
        val url = "${gatewayUrl.trimEnd('/')}/v1/commands"
        val body = request.toJson().toString().toRequestBody(JSON_MEDIA)

        val httpRequest = Request.Builder()
            .url(url)
            .post(body)
            .addHeader("Authorization", "Bearer $token")
            .addHeader("Content-Type", "application/json; charset=utf-8")
            .build()

        try {
            val response = client.newCall(httpRequest).execute()
            val responseBody = response.body?.string() ?: ""
            if (response.isSuccessful) {
                CommandResponse.fromJson(org.json.JSONObject(responseBody))
            } else {
                // 鉴权失败、网关错误等
                CommandResponse(
                    status = "error",
                    taskId = null,
                    reply = "网关错误 ${response.code}: $responseBody",
                    needConfirm = false,
                    confirmCode = null
                )
            }
        } catch (e: IOException) {
            CommandResponse(
                status = "error",
                taskId = null,
                reply = "网络连接失败：${e.message}",
                needConfirm = false,
                confirmCode = null
            )
        }
    }
}
