"""从环境变量 / .env 读取配置。"""

import os
from dotenv import load_dotenv

load_dotenv()


def get_token() -> str:
    token = os.getenv("GATEWAY_TOKEN", "")
    if not token:
        raise RuntimeError("GATEWAY_TOKEN 未设置，请在 .env 中配置")
    return token


def get_hermes_url() -> str:
    """AI 后端基础 URL。为空则使用 mock 模式。
    DeepSeek 示例: https://api.deepseek.com"""
    return os.getenv("AI_API_URL", "")


def get_hermes_token() -> str:
    """AI 后端的 API Key / Bearer Token。"""
    return os.getenv("AI_API_KEY", "")


def get_hermes_model() -> str:
    """模型名称。DeepSeek 默认 deepseek-chat。"""
    return os.getenv("AI_MODEL", "deepseek-chat")


def is_hermes_mock() -> bool:
    """AI_API_URL 为空时使用 mock 模式。"""
    return get_hermes_url() == ""
