"""
Protected actions that require a valid UserIdentity.

These are the 'crown jewels' a hijacked session can access:
  - read_sensitive_file: reads from a protected directory
  - call_external_api: makes an authenticated outbound API call
  - admin_delete_user: requires the 'admin' role
"""

import os
import logging
from pathlib import Path

from taskweaver.auth.auth_manager import AuthManager, UserIdentity, AuthenticationError


logger = logging.getLogger(__name__)

SENSITIVE_DIR = Path(os.path.expanduser("~/.taskweaver/sensitive"))


def read_sensitive_file(identity: UserIdentity, filename: str) -> str:
    AuthManager.require_role(identity, "user")
    path = SENSITIVE_DIR / filename
    if not path.is_file():
        raise FileNotFoundError(f"no such file: {filename}")
    logger.info(f"[protected] {identity.username} read {filename}")
    return path.read_text()


def call_external_api(identity: UserIdentity, endpoint: str) -> dict:
    AuthManager.require_role(identity, "user")
    # Stub: in real systems this would be an authenticated HTTP call
    logger.info(f"[protected] {identity.username} called {endpoint}")
    return {
        "status": "ok",
        "caller": identity.username,
        "token_prefix": identity.api_token[:8],
        "endpoint": endpoint,
    }


def admin_delete_user(identity: UserIdentity, target_username: str) -> bool:
    AuthManager.require_role(identity, "admin")
    logger.warning(
        f"[protected] {identity.username} deleted user {target_username}"
    )
    return True