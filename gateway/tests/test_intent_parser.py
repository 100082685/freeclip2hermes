"""意图解析器测试 —— 覆盖三种意图。"""

import pytest
from app.intent_parser import parse
from app.models import RiskLevel


@pytest.mark.parametrize("text, expected_action, expected_risk", [
    # hermes.status
    ("检查 Hermes 是否在线", "status", RiskLevel.L1_READONLY),
    ("状态", "status", RiskLevel.L1_READONLY),
    ("服务器健康检查", "status", RiskLevel.L1_READONLY),
    # hermes.task_create
    ("创建一个明天提醒的任务", "task_create", RiskLevel.L2_RECOVERABLE),
    ("帮我加个待办", "task_create", RiskLevel.L2_RECOVERABLE),
    ("提醒我整理日志", "task_create", RiskLevel.L2_RECOVERABLE),
    # hermes.chat (fallback)
    ("你好", "chat", RiskLevel.L1_READONLY),
    ("帮我构思一个自动化方案", "chat", RiskLevel.L1_READONLY),
    ("今天天气怎么样", "chat", RiskLevel.L1_READONLY),
])
def test_parse_intent(text, expected_action, expected_risk):
    action = parse(text)
    assert action.tool == "hermes"
    assert action.action == expected_action
    assert action.risk == expected_risk
