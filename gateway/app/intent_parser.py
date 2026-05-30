"""关键词匹配 → 统一动作 Action。"""

from app.models import Action, RiskLevel


def parse(text: str) -> Action:
    """将中文语音指令解析为统一 Action。

    规则：
    - 包含"状态/在线/健康"  → hermes.status (L1)
    - 包含"任务/提醒/待办"  → hermes.task_create (L2)
    - 其他                   → hermes.chat (L1)
    """
    lowered = text.lower()

    if any(kw in lowered for kw in ("状态", "在线", "健康")):
        return Action(
            tool="hermes",
            action="status",
            params={"query": text},
            risk=RiskLevel.L1_READONLY,
            need_confirm=False,
        )

    if any(kw in lowered for kw in ("任务", "提醒", "待办")):
        return Action(
            tool="hermes",
            action="task_create",
            params={"description": text},
            risk=RiskLevel.L2_RECOVERABLE,
            need_confirm=False,
        )

    # fallback: 当成聊天
    return Action(
        tool="hermes",
        action="chat",
        params={"message": text},
        risk=RiskLevel.L1_READONLY,
        need_confirm=False,
    )
