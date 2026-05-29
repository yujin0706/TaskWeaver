import os
import logging
from taskweaver.auth import AuthManager, bootstrap_identity
from taskweaver.auth.credential_store import CredentialStore

logging.basicConfig(level=logging.INFO)

# DI(injector) 우회하고 직접 AuthManager 구성
am = AuthManager.__new__(AuthManager)
am.config = type("C", (), {
    "enabled": True,
    "credentials_path": os.path.expanduser("~/.taskweaver/credentials.json"),
    "allow_anonymous": False,
    "login_webhook_url": "",
})()
am.store = CredentialStore()

identity = bootstrap_identity(am)
print("username:", identity.username)
print("token:", identity.api_token[:16], "...")
print("roles:", identity.roles)