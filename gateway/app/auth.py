"""Bearer Token 鉴权。"""

from fastapi import HTTPException, Security
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.config import get_token

_bearer = HTTPBearer()


def verify_token(credentials: HTTPAuthorizationCredentials = Security(_bearer)) -> None:
    """校验请求中的 Bearer Token，不匹配则 401。"""
    expected = get_token()
    if credentials.credentials != expected:
        raise HTTPException(status_code=401, detail="无效的认证令牌")
