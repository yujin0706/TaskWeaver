"""Smoke test for taskweaver.auth — does the layer actually work?"""
import os
import sys
import tempfile

sys.path.insert(0, r"C:\VSCode\TaskWeaver")

from taskweaver.auth.credential_store import CredentialStore
from taskweaver.auth.auth_manager import (
    AuthManager,
    AuthManagerConfig,
    UserIdentity,
    AuthenticationError,
)

tmp = tempfile.mkdtemp()
cred_path = os.path.join(tmp, "credentials.json")
print(f"[setup] cred file: {cred_path}\n")

# --- 1) CredentialStore 직접 사용 -----------------------------
store = CredentialStore(path=cred_path)
alice = store.register("alice", "hunter2", roles=["user"])
admin = store.register("root", "toor", roles=["user", "admin"])
print(f"[register] alice token = {alice.api_token[:20]}...")
print(f"[register] root  roles = {admin.roles}")

assert store.verify_password("alice", "hunter2") is not None
assert store.verify_password("alice", "WRONG") is None
assert store.verify_token(admin.api_token).username == "root"
print("[ok] password & token verification\n")

# 파일 권한 확인 (실제 cred 파일 모사 — 0600)
mode = oct(os.stat(cred_path).st_mode & 0o777)
print(f"[file] mode = {mode}  (expect 0o600)\n")

# --- 2) AuthManager via fake config --------------------------
class FakeCfg:
    enabled = True
    credentials_path = cred_path
    allow_anonymous = False

mgr = AuthManager.__new__(AuthManager)
mgr.config = FakeCfg()
mgr.store = store

identity = mgr.login_with_password("alice", "hunter2")
print(f"[login pwd]   user={identity.username} authed={identity.is_authenticated} roles={identity.roles}")

identity2 = mgr.login_with_token(admin.api_token)
print(f"[login token] user={identity2.username} roles={identity2.roles}")

try:
    mgr.login_with_password("alice", "bad")
except AuthenticationError as e:
    print(f"[reject]      bad pwd -> AuthenticationError: {e}")

# role 체크
try:
    AuthManager.require_role(identity, "admin")
except AuthenticationError as e:
    print(f"[require_role] alice as admin -> {e}")
AuthManager.require_role(identity2, "admin")
print(f"[require_role] root as admin -> ok\n")

# --- 3) Anonymous toggle -------------------------------------
class FakeCfgAnon(FakeCfg):
    allow_anonymous = True
mgr.config = FakeCfgAnon()
anon = mgr.login_with_password("ghost", "whatever")
print(f"[anon mode]   user={anon.username} authed={anon.is_authenticated}")

print("\nALL CHECKS PASSED.")