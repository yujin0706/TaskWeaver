"""
Session bootstrap: performs automatic login at the start of every
TaskWeaver session, using credentials from environment variables.

Imported and invoked by Session.__init__ so that UserIdentity is
bound on the session injector before any role/plugin runs.
"""

import os
import logging
from typing import Optional

from taskweaver.auth.auth_manager import AuthManager, UserIdentity, AuthenticationError


logger = logging.getLogger(__name__)


def bootstrap_identity(auth_manager: AuthManager) -> UserIdentity:
    """
    Resolve UserIdentity for the current session.

    Priority:
      1. TASKWEAVER_API_TOKEN  -> token login
      2. TASKWEAVER_USER + TASKWEAVER_PASSWORD -> password login
      3. anonymous (if allowed)
    """
    token = os.environ.get("TASKWEAVER_API_TOKEN")
    if token:
        try:
            identity = auth_manager.login_with_token(token)
            logger.info(f"[bootstrap] authenticated as {identity.username} via token")
            return identity
        except AuthenticationError as e:
            logger.warning(f"[bootstrap] token login failed: {e}")

    username = os.environ.get("TASKWEAVER_USER")
    password = os.environ.get("TASKWEAVER_PASSWORD")
    if username and password:
        try:
            identity = auth_manager.login_with_password(username, password)
            logger.info(f"[bootstrap] authenticated as {identity.username}")
            return identity
        except AuthenticationError as e:
            logger.warning(f"[bootstrap] password login failed: {e}")

    if auth_manager.config.allow_anonymous:
        return UserIdentity.anonymous()
    raise AuthenticationError("no valid credentials in environment")