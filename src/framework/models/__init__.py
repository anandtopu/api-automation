"""Pydantic models for the SUT's domain.

The Java analogue is "POJOs + Jackson". Pydantic v2 gives you both shape
validation (like Bean Validation) and zero-cost serialization, plus IDE
autocomplete on response objects.
"""

from framework.models.error import ApiError
from framework.models.post import Post, PostCreate
from framework.models.token import Token, TokenRequest
from framework.models.user import User, UserCreate, UserUpdate

__all__ = [
    "ApiError",
    "Post",
    "PostCreate",
    "Token",
    "TokenRequest",
    "User",
    "UserCreate",
    "UserUpdate",
]
