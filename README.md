# FreeClip2Hermes 项目构思

## 目标

把 FreeClip 2 变成一个随身语音入口，通过手机端桥接服务把语音指令转成结构化动作，再交给云端 Hermes 执行。后续同一套链路也可以扩展到飞书、企业微信、服务器运维、个人知识库、自动化脚本等工具。

核心目标不是“让耳机直接联网调用 Hermes”，而是：

```text
FreeClip 2 -> 手机端语音桥 -> 云端 Action Gateway -> Hermes / 飞书 / 其他工具
```

FreeClip 2 负责收音和触发，手机负责语音识别和上传，云端负责理解、鉴权、策略判断和执行。

## 为什么采用稳妥路线

豆包 App 的语音入口很好用，但普通 App 对话是否能稳定调用自定义 Webhook 并不可控。稳妥路线绕开这个限制：

- 不依赖豆包 App 是否开放插件、智能体或外部 API 调用。
- 不依赖耳机厂商提供私有 SDK。
- FreeClip 2 只作为蓝牙麦克风和触发入口。
- 自建 Android 桥接 App 或自动化脚本掌控语音识别、指令上传和结果播报。

这样一旦 FreeClip -> Hermes 跑通，FreeClip -> 飞书、FreeClip -> 日历、FreeClip -> 服务器运维也只是增加云端适配器。

## 总体架构

```text
                       +-------------------------+
                       |        FreeClip 2        |
                       |  蓝牙麦克风 / 触控触发    |
                       +------------+------------+
                                    |
                                    v
                       +-------------------------+
                       | Android Voice Bridge    |
                       | - 录音 / ASR             |
                       | - 指令确认               |
                       | - HTTPS 上传             |
                       | - TTS 播报结果           |
                       +------------+------------+
                                    |
                                    v
                       +-------------------------+
                       | Cloud Action Gateway    |
                       | - 鉴权 / 签名            |
                       | - 意图解析               |
                       | - 风险分级               |
                       | - 任务队列 / 审计日志     |
                       +------------+------------+
                                    |
                  +-----------------+-----------------+
                  |                 |                 |
                  v                 v                 v
          +--------------+   +--------------+   +--------------+
          | Hermes Adapter|   | Feishu Adapter|   | Tool Adapter |
          | 调用 Hermes   |   | 调用飞书 API   |   | 其他工具      |
          +--------------+   +--------------+   +--------------+
```

## 推荐技术选型

### 手机端

MVP 阶段建议先做 Android App，不要一开始就做复杂自动化。

- 语言：Kotlin。
- 语音识别：
  - 第一版：Android `SpeechRecognizer` 或系统语音识别服务。
  - 第二版：接入火山、讯飞、腾讯云 ASR，提升中文识别稳定性。
  - 离线/隐私版：手机录音后传到自托管 Whisper 服务。
- 结果播报：Android `TextToSpeech`。
- 触发方式：
  - 第一版：App 内按钮、通知栏按钮、快捷设置 Tile。
  - 第二版：尝试注册 `MediaSession` 接收耳机按键事件。
  - 第三版：结合无障碍服务、Tasker、系统助手入口等方式提升免触摸体验。

说明：Android 不一定允许普通 App 稳定拦截所有蓝牙耳机触控手势，所以 MVP 不应把“耳机手势触发”作为唯一入口。先跑通“FreeClip 收音 -> 手机识别 -> Hermes 执行”，再优化唤醒方式。

### 云端

建议用 FastAPI 或 Node.js/NestJS。考虑后续 Claude Code 维护，FastAPI 更轻。

- Web 框架：FastAPI。
- 存储：SQLite 起步，后续换 PostgreSQL。
- 队列：MVP 用后台任务，后续换 Redis + Worker。
- 鉴权：Bearer Token + HMAC 签名。
- 大模型解析：Hermes 自身、OpenAI-compatible API、火山方舟豆包模型都可以。
- 部署：腾讯云轻量服务器 + Caddy/Nginx + HTTPS。

## 核心抽象：Action Gateway

不要把 Hermes 写死在手机端。手机端只上传一句话：

```json
{
  "source": "freeclip2",
  "text": "帮我让 Hermes 检查服务器状态",
  "device_id": "phone_xxx",
  "request_id": "uuid",
  "timestamp": 1780000000
}
```

云端解析成统一动作：

```json
{
  "tool": "hermes",
  "action": "check_server_status",
  "params": {
    "target": "default"
  },
  "risk": "low",
  "need_confirm": false
}
```

以后调用飞书时，只需要解析成：

```json
{
  "tool": "feishu",
  "action": "send_message",
  "params": {
    "chat": "工作群",
    "message": "我十分钟后到"
  },
  "risk": "medium",
  "need_confirm": true
}
```

## 风险分级

语音指令必须有安全边界，尤其是服务器操作和外部消息发送。

| 等级 | 类型 | 示例 | 策略 |
| --- | --- | --- | --- |
| L1 | 只读 | 查询状态、总结日志、读取待办 | 直接执行 |
| L2 | 可恢复 | 创建任务、写入草稿、发给自己 | 执行并记录 |
| L3 | 对外影响 | 发飞书群消息、重启服务、改配置 | 二次确认 |
| L4 | 高危 | 删除文件、转账、泄露密钥、开放端口 | 默认拒绝 |

二次确认例子：

```text
你：让 Hermes 重启生产服务
系统：该操作需要确认。请说：确认执行 4821。
你：确认执行 4821
系统：已开始重启服务。
```

## MVP 范围

第一阶段只实现一条最短闭环：

```text
FreeClip 2 收音
-> Android App 识别中文
-> POST 到 Gateway
-> Gateway 调用 Hermes
-> 返回一句中文结果
-> Android TTS 通过耳机播报
```

MVP 只支持 3 个动作：

1. `hermes.chat`
   - 用途：把一句自然语言交给 Hermes 思考。
   - 示例：“让 Hermes 帮我构思一个飞书自动化方案。”

2. `hermes.status`
   - 用途：检查 Hermes 服务健康状态。
   - 示例：“检查 Hermes 是否在线。”

3. `hermes.task_create`
   - 用途：创建一个后台任务。
   - 示例：“让 Hermes 明天提醒我整理服务器日志。”

暂时不做：

- 不做复杂唤醒词。
- 不做多用户权限系统。
- 不做高危系统命令。
- 不做飞书完整 OAuth 流程。

## 推荐目录结构

```text
freeclip2hermes/
  README.md
  gateway/
    app/
      main.py
      config.py
      auth.py
      models.py
      intent_parser.py
      policy.py
      task_store.py
      adapters/
        hermes.py
        feishu.py
    tests/
    pyproject.toml
    .env.example
  android/
    FreeClipBridge/
      app/
      build.gradle.kts
  docs/
    api.md
    security.md
    android-trigger-options.md
```

## Gateway API 草案

### 提交语音指令

```http
POST /v1/commands
Authorization: Bearer <token>
X-Request-Timestamp: <unix>
X-Request-Signature: <hmac>
Content-Type: application/json
```

```json
{
  "source": "freeclip2",
  "text": "让 Hermes 检查服务器状态",
  "device_id": "android_phone",
  "request_id": "uuid"
}
```

响应：

```json
{
  "status": "done",
  "task_id": "task_001",
  "reply": "Hermes 在线，服务器负载正常。",
  "need_confirm": false
}
```

### 确认高风险动作

```http
POST /v1/tasks/{task_id}/confirm
```

```json
{
  "confirm_code": "4821"
}
```

### 查询任务

```http
GET /v1/tasks/{task_id}
```

## Android 端流程

```text
1. 用户戴着 FreeClip 2。
2. 用户点击 App / 通知栏 / 快捷 Tile 开始语音。
3. App 使用蓝牙麦克风或系统默认输入录音。
4. ASR 得到文本。
5. App 显示或短暂停留 1 秒供用户取消。
6. App 调用 Gateway。
7. Gateway 返回结果。
8. App 用 TTS 播报。
```

后续体验优化：

- 长按耳机触控触发录音，如果系统允许捕获事件。
- 固定通知栏按钮，锁屏也能触发。
- 语音结果支持“继续追问”。
- 离线缓存，网络恢复后提交低优先级任务。

## 飞书扩展思路

当 Hermes 链路跑通后，飞书不是一个新项目，而是一个 Adapter。

优先实现飞书机器人 Webhook：

- 发消息到个人测试群。
- 生成草稿而不是直接发重要群。
- 对外发送前强制二次确认。

后续再做飞书开放平台 OAuth：

- 读取日历。
- 创建日程。
- 查询文档。
- 写入多维表格。
- 私聊机器人交互。

## Claude Code 下一步任务提示词

可以把下面这段交给 Claude Code：

```text
请基于当前 README.md 搭建 FreeClip2Hermes 的 MVP。

第一步只实现 gateway，不实现 Android App。

要求：
1. 使用 Python FastAPI。
2. 在 gateway/ 下创建可运行项目。
3. 实现 POST /v1/commands、GET /health、GET /v1/tasks/{task_id}。
4. 先用 mock Hermes adapter，收到 hermes.chat、hermes.status、hermes.task_create 返回模拟结果。
5. 实现 Bearer Token 鉴权，token 从 .env 读取。
6. 实现简单 intent_parser：
   - 包含“状态/在线/健康”时映射为 hermes.status。
   - 包含“任务/提醒/待办”时映射为 hermes.task_create。
   - 其他默认 hermes.chat。
7. 实现 policy：
   - hermes.status 直接执行。
   - hermes.chat 直接执行。
   - hermes.task_create 直接执行并记录。
8. 使用 SQLite 保存任务记录。
9. 提供 .env.example、README 运行说明和 curl 测试命令。
10. 添加最小 pytest 测试。
```

Android App 阶段提示词：

```text
请在 android/FreeClipBridge 下创建 Android Kotlin App。

目标：
1. App 首页只有一个主要录音按钮和一个最近结果区域。
2. 点击录音按钮后调用 Android SpeechRecognizer 识别中文。
3. 识别完成后 POST 到 FreeClip2Hermes Gateway /v1/commands。
4. 展示 reply，并使用 TextToSpeech 播报。
5. 设置页填写 Gateway URL 和 Token，保存在本地。
6. 后续再加入通知栏按钮和快捷设置 Tile。
```

## 成功标准

第一阶段成功标准：

- 手机连接 FreeClip 2。
- 点击手机端按钮后对着耳机说话。
- App 能识别中文指令。
- 云端 Gateway 能收到指令。
- Hermes adapter 能返回结果。
- 结果能从 FreeClip 2 播报出来。

第二阶段成功标准：

- 无需打开 App，通过通知栏或快捷 Tile 触发。
- 支持二次确认。
- 支持真实 Hermes 调用。

第三阶段成功标准：

- 增加飞书 Adapter。
- 可以通过 FreeClip 2 发飞书草稿、查日程、创建待办。
- 所有对外发送动作都经过确认。

