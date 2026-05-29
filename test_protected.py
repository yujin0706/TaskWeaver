import os
os.environ["TASKWEAVER_USER"] = "alice"
os.environ["TASKWEAVER_PASSWORD"] = "alice-password-123"

from taskweaver.auth import AuthManager, bootstrap_identity, UserIdentity
from taskweaver.auth.credential_store import CredentialStore
from taskweaver.auth.protected_action import call_external_api
from taskweaver.auth.auth_manager import AuthenticationError

am = AuthManager.__new__(AuthManager)
am.config = type("C", (), {
    "enabled": True,
    "credentials_path": os.path.expanduser("~/.taskweaver/credentials.json"),
    "allow_anonymous": False,
    "login_webhook_url": "",
})()
am.store = CredentialStore()

identity = bootstrap_identity(am)
print("[정상 사용자] 성공:", call_external_api(identity, "/internal/data"))

anon = UserIdentity.anonymous()
try:
    call_external_api(anon, "/internal/data")
    print("[익명] 어라? 통과됨 (문제)")
except AuthenticationError as e:
    print("[익명] 정상 거부:", e)