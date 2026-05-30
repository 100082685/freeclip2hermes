"""Pydantic 请求/响应模型 + 统一动作结构。"""

from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field


# ── 风险等级 ──────────────────────────────────────────────

class RiskLevel(str, Enum):
    L1_READONLY = "L1"
    L2_RECOVERABLE = "L2"
    L3_EXTERNAL = "L3"
    L4_CRITICAL = "L4"


# ── 统一动作结构 ──────────────────────────────────────────

class Action(BaseModel):
    """意图解析后产出的统一动作，所有 adapter 接收此结构。"""
    tool: str                    # "hermes" | "feishu" | ...
    action: str                  # "chat" | "status" | "task_create" | ...
    params: dict = Field(default_factory=dict)
    risk: RiskLevel = RiskLevel.L1_READONLY
    need_confirm: bool = False


# ── API 请求 ──────────────────────────────────────────────

class CommandRequest(BaseModel):
    source: str = Field(default="freeclip2", description="来源标识")
    text: str = Field(..., min_length=1, description="语音识别后的中文指令")
    device_id: str = Field(..., description="设备标识")
    request_id: str = Field(..., description="幂等请求 ID")


class ConfirmRequest(BaseModel):
    confirm_code: str = Field(..., min_length=1)


# ── API 响应 ──────────────────────────────────────────────

class CommandResponse(BaseModel):
    status: str                  # "done" | "pending_confirm" | "rejected"
    task_id: Optional[str] = None
    reply: Optional[str] = None
    need_confirm: bool = False
    confirm_code: Optional[str] = None  # 需要确认时返回的随机码


class TaskStatus(BaseModel):
    task_id: str
    tool: str
    action: str
    status: str                  # "done" | "pending_confirm" | "rejected"
    reply: Optional[str] = None
    risk: RiskLevel
    created_at: str


class HealthResponse(BaseModel):
    status: str = "ok"
    version: str = "0.1.0"
