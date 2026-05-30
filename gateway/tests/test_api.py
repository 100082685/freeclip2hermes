"""API 集成测试 —— 覆盖三个端点。"""

import pytest
from httpx import ASGITransport, AsyncClient
from app.main import app
from app.config import get_token
from app.task_store import init_db


@pytest.fixture(autouse=True)
def _init_db():
    """每个测试前确保 DB 表已创建（ASGITransport 不触发 lifespan）。"""
    init_db()


@pytest.fixture
def token():
    return get_token()


@pytest.fixture
def auth_headers(token):
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.anyio
async def test_health():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


@pytest.mark.anyio
async def test_submit_command_chat(auth_headers):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.post(
            "/v1/commands",
            json={
                "source": "test",
                "text": "帮我构思一个自动化方案",
                "device_id": "test_device",
                "request_id": "req-001",
            },
            headers=auth_headers,
        )
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "done"
    assert data["task_id"] is not None
    assert data["reply"] is not None


@pytest.mark.anyio
async def test_submit_command_status(auth_headers):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.post(
            "/v1/commands",
            json={
                "source": "test",
                "text": "检查 Hermes 是否在线",
                "device_id": "test_device",
                "request_id": "req-002",
            },
            headers=auth_headers,
        )
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "done"


@pytest.mark.anyio
async def test_submit_command_unauthorized():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.post(
            "/v1/commands",
            json={
                "source": "test",
                "text": "测试",
                "device_id": "test_device",
                "request_id": "req-003",
            },
            headers={"Authorization": "Bearer wrong-token"},
        )
    assert resp.status_code == 401


@pytest.mark.anyio
async def test_query_task_after_submit(auth_headers):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # 先提交
        submit = await client.post(
            "/v1/commands",
            json={
                "source": "test",
                "text": "检查状态",
                "device_id": "test_device",
                "request_id": "req-005",
            },
            headers=auth_headers,
        )
        task_id = submit.json()["task_id"]

        # 再查询
        query = await client.get(f"/v1/tasks/{task_id}", headers=auth_headers)
    assert query.status_code == 200
    data = query.json()
    assert data["task_id"] == task_id
    assert data["status"] == "done"


@pytest.mark.anyio
async def test_query_nonexistent_task(auth_headers):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get("/v1/tasks/nonexistent-999", headers=auth_headers)
    assert resp.status_code == 404
