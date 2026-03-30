import os
import logging
try:
    from authlib.integrations.starlette_client import OAuth
    from starlette.config import Config
    _has_authlib = True
except ImportError:
    _has_authlib = False

logger = logging.getLogger(__name__)

oauth = None

if _has_authlib:
    # Initialize Configuration for OAuth Clients (Needs Google/Microsoft details in .env)
    starlette_config = Config('.env')
    oauth = OAuth(starlette_config)

    SSO_PROVIDER = os.getenv("SSO_PROVIDER", "google").lower()

    if SSO_PROVIDER == "google":
        oauth.register(
            name='corp_sso',
            server_metadata_url='https://accounts.google.com/.well-known/openid-configuration',
            client_kwargs={'scope': 'openid email profile'}
        )
        logger.info("[*] Configured Google Workspace SSO Integration.")
        
    elif SSO_PROVIDER == "microsoft":
        # Azure AD Configuration
        tenant_id = os.getenv("AZURE_TENANT_ID", "common")
        oauth.register(
            name='corp_sso',
            server_metadata_url=f'https://login.microsoftonline.com/{tenant_id}/v2.0/.well-known/openid-configuration',
            client_kwargs={'scope': 'openid email profile'}
        )
        logger.info("[*] Configured Microsoft Azure AD SSO Integration.")
else:
    logger.warning("Authlib not installed. SSO endpoints will be disabled.")
