# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 项目概述

FreeClip2Heremes — 把华为 FreeClip 2 耳机变成随身语音入口，通过手机桥接 + 云端网关调用 Hermes/飞书等工具。

核心链路：`FreeClip 2 → Android Voice Bridge → Cloud Action Gateway → Hermes/飞书/其他`

## 架构分层

```
android/FreeClipBridge/     # Kotlin Android App — 录音、ASR、TTS播报、HTTP上传
gateway/                    # Python FastAPI — Action Gateway 云端服务
  app/
    main.py                 # FastAPI 入口
    config.py               # 从 .env 读配置
    auth.py                 # Bearer Token + HMAC 签名鉴权
    models.py               # Pydantic 模型 + SQLite ORM
    intent_parser.py        # 文本→统一动作(hermes.chat/status/task_create)
    policy.py               # 风险分级 L1-L4 + 执行策略
    task_store.py           # SQLite 任务持久化
    adapters/
      hermes.py             # Hermes 适配器
      feishu.py             # 飞书适配器（第二阶段）
  tests/
  pyproject.toml
docs/
  api.md
  security.md
```

## 风险分级（policy.py 核心约定）

| 等级 | 策略 |
|------|------|
| L1 只读 | 直接执行 |
| L2 可恢复 | 执行并记录 |
| L3 对外影响 | 二次确认 |
| L4 高危 | 默认拒绝 |

MCP 阶段只做 L1/L2 操作，不做删除、重启、转账等高危动作。

## MVP 范围

**第一阶段只实现 gateway，不写 Android App。**

三个动作：
- `hermes.chat` — 自然语言问 Hermes（L1）
- `hermes.status` — 检查 Hermes 健康状态（L1）
- `hermes.task_create` — 创建后台任务（L2）

先 mock Hermes adapter，后续接入真实 Hermes。

## 常用命令

```bash
# 安装依赖
cd gateway && pip install -e ".[dev]"

# 启动开发服务器
uvicorn app.main:app --reload --port 8000

# 运行测试
cd gateway && pytest -v

# 运行单个测试
cd gateway && pytest tests/test_intent_parser.py -v

# 快速冒烟测试（curl）
curl -X POST http://localhost:8000/v1/commands \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"source":"test","text":"检查 Hermes 是否在线","device_id":"test","request_id":"test-001"}'
```

## 开发约定

- **所有新功能先写测试**，后写实现。gateway 必须保持可独立运行和测试，不依赖 Android 端。
- **Adapter 模式**：接入新工具（飞书、日历、服务器运维）时，在 `adapters/` 下新增模块，不修改 `intent_parser.py` 和 `policy.py` 的核心逻辑。intent_parser 只负责输出统一动作格式 `{tool, action, params, risk, need_confirm}`。
- **手机端只传语音文本**，不做意图理解。云端 Gateway 统一负责解析、鉴权、分流。
- **配置从环境变量读取**（`python-dotenv`），`.env` 不入 git。提供 `.env.example` 作为模板。
- **鉴权**：Bearer Token 做身份校验，HMAC 签名防重放。签名校验逻辑集中在 `auth.py`。
- **任务存储**：MVP 用 SQLite（`task_store.py` 封装），后续平滑迁移 PostgreSQL，不暴露 ORM 细节到路由层。
