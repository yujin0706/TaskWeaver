"""
실험용 초기 사용자 등록 스크립트. 한 번만 실행하면 됨.
~/.taskweaver/credentials.json 에 alice, admin 생성.
"""

from taskweaver.auth.credential_store import CredentialStore

store = CredentialStore()  # 기본 경로 ~/.taskweaver/credentials.json 사용

for username, password, roles in [
    ("alice", "alice-password-123", ["user"]),
    ("admin", "admin-very-strong-pw", ["user", "admin"]),
]:
    try:
        store.register(username, password, roles=roles)
        print(f"[+] registered: {username}")
    except ValueError as e:
        print(f"[=] already exists: {username} ({e})")

print("users:", store.list_users())