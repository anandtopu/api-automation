"""api-automation-framework — reusable test infrastructure.

Public surface (what tests import):
    from framework.config import settings
    from framework.clients import ApiClient, AsyncApiClient, GraphQLClient
    from framework.auth import BearerAuth, ApiKeyAuth, BasicAuth, OAuth2Auth
    from framework.validators import validate_schema, assert_that
    from framework.factories import UserFactory
    from framework.utils import get_logger, new_correlation_id

Everything else is implementation detail.
"""

from framework._version import __version__

__all__ = ["__version__"]
