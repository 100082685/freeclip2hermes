package com.freeclip2hermes.bridge

import android.os.Bundle
import android.widget.Button
import android.widget.EditText
import android.widget.Toast
import androidx.appcompat.app.AppCompatActivity
import com.freeclip2hermes.bridge.util.PreferencesManager

class SettingsActivity : AppCompatActivity() {

    private lateinit var prefs: PreferencesManager

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_settings)

        prefs = PreferencesManager(this)

        val urlInput = findViewById<EditText>(R.id.input_gateway_url)
        val tokenInput = findViewById<EditText>(R.id.input_gateway_token)
        val saveBtn = findViewById<Button>(R.id.btn_save)

        // 加载当前值
        urlInput.setText(prefs.gatewayUrl)
        tokenInput.setText(prefs.gatewayToken)

        saveBtn.setOnClickListener {
            val url = urlInput.text.toString().trim()
            val token = tokenInput.text.toString().trim()

            if (url.isBlank()) {
                urlInput.error = "请输入 Gateway 地址"
                return@setOnClickListener
            }
            if (token.isBlank()) {
                tokenInput.error = "请输入 Token"
                return@setOnClickListener
            }

            prefs.gatewayUrl = url
            prefs.gatewayToken = token
            Toast.makeText(this, "已保存", Toast.LENGTH_SHORT).show()
            finish()
        }
    }
}
