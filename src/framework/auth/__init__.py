"""Pluggable auth strategies.

All strategies implement the `AuthStrategy` protocol so an `ApiClient` can swap
between them at runtime — same code path tests Basic, API-Key, Bearer, OAuth2.
"""

from framework.auth.api_key import ApiKeyAuth
from framework.auth.basic import BasicAuth
from framework.auth.bearer import BearerAuth
from framework.auth.oauth2 import OAuth2Auth
from framework.auth.strategy import AuthStrategy, NoAuth

__all__ = [
    "ApiKeyAuth",
    "AuthStrategy",
    "BasicAuth",
    "BearerAuth",
    "NoAuth",
    "OAuth2Auth",
]
