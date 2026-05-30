"""策略判定测试 —— 覆盖 L1-L4。"""

from app.policy import evaluate
from app.models import Action, RiskLevel


def _make_action(risk: RiskLevel) -> Action:
    return Action(tool="hermes", action="test", risk=risk)


def test_l1_allowed_direct():
    d = evaluate(_make_action(RiskLevel.L1_READONLY))
    assert d.allowed and not d.need_confirm


def test_l2_allowed_direct():
    d = evaluate(_make_action(RiskLevel.L2_RECOVERABLE))
    assert d.allowed and not d.need_confirm


def test_l3_needs_confirm():
    d = evaluate(_make_action(RiskLevel.L3_EXTERNAL))
    assert d.allowed and d.need_confirm


def test_l4_rejected():
    d = evaluate(_make_action(RiskLevel.L4_CRITICAL))
    assert not d.allowed
