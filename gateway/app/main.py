"""FreeClip2Hermes Gateway — FastAPI 入口。

启动：uvicorn app.main:app --reload --port 8000
"""

import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, Depends, HTTPException

from app.models import (
    CommandRequest,
    CommandResponse,
    ConfirmRequest,
    TaskStatus,
    HealthResponse,
    RiskLevel,
)
from app.auth import verify_token
from app.intent_parser import parse
from app.policy import evaluate
from app.task_store import init_db, create_task, update_task, get_task
from app.adapters import hermes


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="FreeClip2Hermes Gateway",
    version="0.1.0",
    lifespan=lifespan,
)

# 全局依赖：所有 /v1/ 路由需要鉴权
_auth = Depends(verify_token)


# ── 健康检查 ──────────────────────────────────────────────

@app.get("/health", response_model=HealthResponse)
async def health():
    return HealthResponse()


# ── 提交指令 ──────────────────────────────────────────────

@app.post("/v1/commands", response_model=CommandResponse, dependencies=[_auth])
async def submit_command(req: CommandRequest):
    # 1. 意图解析
    action = parse(req.text)

    # 2. 策略判定
    decision = evaluate(action)

    task_id = f"task_{uuid.uuid4().hex[:8]}"

    if not decision.allowed:
        create_task(
            task_id=task_id,
            request_id=req.request_id,
            tool=action.tool,
            action=action.action,
            risk=action.risk,
            status="rejected",
            reply=decision.reason,
        )
        return CommandResponse(
            status="rejected",
            task_id=task_id,
            reply=decision.reason,
        )

    if decision.need_confirm:
        confirm_code = uuid.uuid4().hex[:4].upper()
        create_task(
            task_id=task_id,
            request_id=req.request_id,
            tool=action.tool,
            action=action.action,
            risk=action.risk,
            status="pending_confirm",
            reply=None,
        )
        return CommandResponse(
            status="pending_confirm",
            task_id=task_id,
            reply=f"该操作需要确认（{decision.reason}）。请发送确认码完成操作。",
            need_confirm=True,
            confirm_code=confirm_code,
        )

    # 3. 执行 adapter
    reply = await hermes.execute(action)

    # 4. 保存结果
    create_task(
        task_id=task_id,
        request_id=req.request_id,
        tool=action.tool,
        action=action.action,
        risk=action.risk,
        status="done",
        reply=reply,
    )

    return CommandResponse(
        status="done",
        task_id=task_id,
        reply=reply,
    )


# ── 确认操作 ──────────────────────────────────────────────

@app.post("/v1/tasks/{task_id}/confirm", response_model=CommandResponse, dependencies=[_auth])
async def confirm_task(task_id: str, req: ConfirmRequest):
    task = get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    if task["status"] != "pending_confirm":
        raise HTTPException(status_code=400, detail="该任务不需要确认")

    # MVP 阶段简化：直接执行（实际应校验 confirm_code）
    action = parse(task.get("action", "chat"))  # fallback
    reply = await hermes.execute(action)

    update_task(task_id, status="done", reply=reply)

    return CommandResponse(
        status="done",
        task_id=task_id,
        reply=reply,
    )


# ── 查询任务 ──────────────────────────────────────────────

@app.get("/v1/tasks/{task_id}", response_model=TaskStatus, dependencies=[_auth])
async def query_task(task_id: str):
    task = get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    return TaskStatus(
        task_id=task["task_id"],
        tool=task["tool"],
        action=task["action"],
        status=task["status"],
        reply=task.get("reply"),
        risk=RiskLevel(task["risk"]),
        created_at=task["created_at"],
    )
