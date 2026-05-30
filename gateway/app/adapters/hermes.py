"""AI 适配器 — OpenAI 兼容后端（DeepSeek / Hermes / 其他）和 mock 模式。

通过 .env 中的 AI_API_URL 切换后端：
- 空 → mock 模式（离线开发用）
- https://api.deepseek.com → DeepSeek
- 其他 OpenAI 兼容地址 → 自动适配
"""

from app.models import Action
from app.config import get_hermes_url, get_hermes_token, get_hermes_model, is_hermes_mock
import httpx


async def execute(action: Action) -> str:
    """执行动作并返回中文结果。"""
    if is_hermes_mock():
        return _mock_execute(action)

    return await _http_execute(action)


# ── Mock 实现（降级用）──────────────────────────────────

def _mock_execute(action: Action) -> str:
    tool_action = f"{action.tool}.{action.action}"

    if tool_action == "hermes.status":
        return "AI 服务运行正常，所有组件在线。（mock 模式）"

    if tool_action == "hermes.task_create":
        desc = action.params.get("description", "")
        return f"已创建任务：{desc}，将在指定时间提醒。（mock 模式）"

    if tool_action == "hermes.chat":
        msg = action.params.get("message", "")
        return f"收到：{msg}\n（mock 模式 — 配置 AI_API_URL 后接入真实 AI）"

    return f"未知动作：{tool_action}"


# ── HTTP 实现（OpenAI 兼容 API）─────────────────────────

SYSTEM_PROMPT = (
    "你是 FreeClip2Hermes 的 AI 助手。请用简洁的中文回复，"
    "直接给出答案，不要冗长的铺垫。"
    "如果用户说的事需要创建任务或设置提醒，请确认已记录并给出任务概要。"
)


async def _http_execute(action: Action) -> str:
    base_url = get_hermes_url().rstrip("/")
    token = get_hermes_token()
    tool_action = f"{action.tool}.{action.action}"

    if tool_action == "hermes.status":
        return await _check_health(base_url, token)

    if tool_action == "hermes.task_create":
        desc = action.params.get("description", "")
        return await _chat(
            base_url, token,
            user_message=f"请帮我创建一个任务：{desc}",
        )

    if tool_action == "hermes.chat":
        msg = action.params.get("message", "")
        return await _chat(base_url, token, user_message=msg)

    return f"未知动作：{tool_action}"


async def _check_health(base_url: str, token: str) -> str:
    """探测 AI 服务连通性：先试 /models（OpenAI 标准），再试 /health。"""
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    async with httpx.AsyncClient(timeout=15.0) as client:
        for path in ["/models", "/v1/models", "/health"]:
            try:
                resp = await client.get(f"{base_url}{path}", headers=headers)
                if resp.status_code == 200:
                    return "AI 服务运行正常，所有组件在线。"
            except Exception:
                continue

        return "AI 服务连接失败，请检查 AI_API_URL 和网络。"


async def _chat(base_url: str, token: str, user_message: str) -> str:
    """OpenAI 兼容的 chat completions 调用。"""
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"

    body = {
        "model": get_hermes_model(),
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_message},
        ],
        "temperature": 0.7,
        "max_tokens": 1024,
    }

    # 探测端点路径：/v1/chat/completions → /chat/completions
    async with httpx.AsyncClient(timeout=60.0) as client:
        for path in ["/v1/chat/completions", "/chat/completions"]:
            try:
                resp = await client.post(
                    f"{base_url}{path}",
                    headers=headers,
                    json=body,
                )
                if resp.status_code == 200:
                    data = resp.json()
                    choices = data.get("choices", [])
                    if choices:
                        return choices[0].get("message", {}).get("content", "")
                    return "AI 返回了空响应。"

                if resp.status_code == 404:
                    continue

                error = _safe_json(resp)
                return f"AI 调用失败 (HTTP {resp.status_code}): {error}"

            except httpx.TimeoutException:
                return "AI 请求超时，请稍后重试。"
            except httpx.ConnectError as e:
                return f"无法连接 AI 服务：{e}"

        return "无法找到 AI 服务的 chat completions 端点。"


def _safe_json(resp: httpx.Response) -> str:
    try:
        return str(resp.json())
    except Exception:
        return resp.text[:200]
