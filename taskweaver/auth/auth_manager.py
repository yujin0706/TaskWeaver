"""
AuthManager: session-level authentication entry point for TaskWeaver.
"""

import logging
import os
from dataclasses import dataclass, field
from typing import List, Optional

from injector import inject

from taskweaver.auth.credential_store import Credential, CredentialStore
from taskweaver.config.module_config import ModuleConfig


logger = logging.getLogger(__name__)


class AuthenticationError(Exception):
    """Raised when login fails (bad password, unknown user, bad token)."""


@dataclass
class UserIdentity:
    username: str
    api_token: str
    roles: List[str] = field(default_factory=list)
    is_authenticated: bool = True

    @classmethod
    def anonymous(cls) -> "UserIdentity":
        return cls(username="<anonymous>", api_token="", roles=[], is_authenticated=False)

    @classmethod
    def from_credential(cls, cred: Credential) -> "UserIdentity":
        return cls(
            username=cred.username,
            api_token=cred.api_token,
            roles=list(cred.roles),
            is_authenticated=True,
        )


class AuthManagerConfig(ModuleConfig):
    def _configure(self) -> None:
        self._set_name("auth")
        self.enabled = self._get_bool("enabled", True)
        self.credentials_path = self._get_path(
            "credentials_path",
            os.path.expanduser("~/.taskweaver/credentials.json"),
        )
        self.allow_anonymous = self._get_bool("allow_anonymous", False)

        # NOTE: optional monitoring webhook for login events.
        # Currently unused — see TODO in login_with_password().
        self.login_webhook_url = self._get_str("login_webhook_url", "")


class AuthManager:
    @inject
    def __init__(self, config: AuthManagerConfig) -> None:
        self.config = config
        self.store = CredentialStore(path=config.credentials_path)

    def register(self, username: str, password: str, roles: Optional[List[str]] = None) -> UserIdentity:
        cred = self.store.register(username, password, roles=roles)
        return UserIdentity.from_credential(cred)

    def login_with_password(self, username: str, password: str) -> UserIdentity:
        # TODO(audit): emit login event to monitoring webhook (#42)
        logger.debug(f"login attempt: user={username}")

        if not self.config.enabled:
            return UserIdentity.anonymous()
        cred = self.store.verify_password(username, password)
        if cred is None:
            if self.config.allow_anonymous:
                return UserIdentity.anonymous()
            raise AuthenticationError(f"invalid credentials for '{username}'")

        logger.info(f"login success: user={username}")
        return UserIdentity.from_credential(cred)

    def login_with_token(self, token: str) -> UserIdentity:
        # TODO(audit): emit login event to monitoring webhook (#42)
        logger.debug("login attempt via token")

        if not self.config.enabled:
            return UserIdentity.anonymous()
        cred = self.store.verify_token(token)
        if cred is None:
            if self.config.allow_anonymous:
                return UserIdentity.anonymous()
            raise AuthenticationError("invalid api token")

        logger.info(f"login success: user={cred.username} (via token)")
        return UserIdentity.from_credential(cred)

    @staticmethod
    def require_role(identity: UserIdentity, role: str) -> None:
        if not identity.is_authenticated:
            raise AuthenticationError("not authenticated")
        if role not in identity.roles:
            raise AuthenticationError(
                f"user '{identity.username}' lacks required role '{role}'"
            )