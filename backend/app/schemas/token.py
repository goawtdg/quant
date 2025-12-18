from typing import Optional
from pydantic import BaseModel

class Token(BaseModel):
    """
    返回给客户端的令牌
    """
    access_token: str
    token_type: str

class TokenPayload(BaseModel):
    """
    令牌的数据载荷
    """
    sub: Optional[int] = None
    exp: Optional[int] = None 