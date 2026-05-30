"""风险分级策略 —— 决定动作能否直接执行。"""

from app.models import Action, RiskLevel


class PolicyDecision:
    """策略判定结果。"""
    allowed: bool
    need_confirm: bool
    reason: str

    def __init__(self, allowed: bool, need_confirm: bool = False, reason: str = ""):
        self.allowed = allowed
        self.need_confirm = need_confirm
        self.reason = reason


def evaluate(action: Action) -> PolicyDecision:
    """对给定动作做策略判定。

    策略表：
    - L1 只读       → 直接执行
    - L2 可恢复     → 执行并记录
    - L3 对外影响   → 二次确认
    - L4 高危       → 默认拒绝
    """
    match action.risk:
        case RiskLevel.L1_READONLY:
            return PolicyDecision(allowed=True, need_confirm=False, reason="只读操作，直接执行")
        case RiskLevel.L2_RECOVERABLE:
            return PolicyDecision(allowed=True, need_confirm=False, reason="可恢复操作，执行并记录")
        case RiskLevel.L3_EXTERNAL:
            return PolicyDecision(allowed=True, need_confirm=True, reason="对外影响操作，需要二次确认")
        case RiskLevel.L4_CRITICAL:
            return PolicyDecision(allowed=False, need_confirm=False, reason="高危操作，默认拒绝")
