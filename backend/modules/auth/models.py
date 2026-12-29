from typing import Literal, Optional

from pydantic import BaseModel, Field

Role = Literal["admin", "manager", "operateur"]
USERNAME_PATTERN = r"^[a-zA-Z0-9_.-]{3,50}$"


class UserCreate(BaseModel):
    username: str = Field(pattern=USERNAME_PATTERN)
    password: str = Field(min_length=8, max_length=128)
    role: Role = "operateur"


class UserLogin(BaseModel):
    username: str
    password: str


class Token(BaseModel):
    access_token: str
    token_type: str
    username: str
    role: str


class TokenData(BaseModel):
    id: Optional[int] = None
    username: Optional[str] = None
    role: Optional[str] = None

    
class BadgeAssign(BaseModel):
    badge_uid: str = Field(pattern=r"^[0-9A-Fa-f]{8}$")
