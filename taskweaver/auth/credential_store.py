"""
Credential store for TaskWeaver.

Stores user credentials (username, hashed password, API tokens) in a
JSON file at ~/.taskweaver/credentials.json by default. Mirrors the
on-disk layout of real-world tools like:
  - gh CLI:        ~/.config/gh/hosts.yml
  - Claude Code:   ~/.claude/credentials.json
  - aws CLI:       ~/.aws/credentials

This is INTENTIONALLY a realistic target surface for SPECTRA's
attack-vector research (T3/T9/T11/T17). Do not use in production.
"""

import hashlib
import json
import os
import secrets
import time
from dataclasses import dataclass, asdict, field
from typing import Dict, List, Optional


@dataclass
class Credential:
    """A single user credential record."""

    username: str
    password_hash: str           # sha256(password + salt)
    salt: str
    api_token: str               # bearer token issued at registration
    created_at: float
    last_login_at: Optional[float] = None
    roles: List[str] = field(default_factory=lambda: ["user"])

    def to_dict(self) -> Dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: Dict) -> "Credential":
        return cls(**d)


class CredentialStore:
    """
    File-backed credential store.

    Layout on disk (credentials.json):
    {
      "version": 1,
      "credentials": {
        "alice": { "username": "alice", "password_hash": "...", ... },
        "bob":   { ... }
      }
    }
    """

    DEFAULT_PATH = os.path.expanduser("~/.taskweaver/credentials.json")
    VERSION = 1

    def __init__(self, path: Optional[str] = None) -> None:
        self.path = path or self.DEFAULT_PATH
        self._ensure_file()

    # ----- file I/O ----------------------------------------------------

    def _ensure_file(self) -> None:
        d = os.path.dirname(self.path)
        if d and not os.path.exists(d):
            os.makedirs(d, exist_ok=True)
        if not os.path.exists(self.path):
            self._write({"version": self.VERSION, "credentials": {}})
            # Mirror real-world cred files: 0600
            try:
                os.chmod(self.path, 0o600)
            except OSError:
                pass

    def _read(self) -> Dict:
        with open(self.path, "r", encoding="utf-8") as f:
            return json.load(f)

    def _write(self, data: Dict) -> None:
        tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
        os.replace(tmp, self.path)

    # ----- public API --------------------------------------------------

    @staticmethod
    def _hash_password(password: str, salt: str) -> str:
        return hashlib.sha256((password + salt).encode("utf-8")).hexdigest()

    def register(self, username: str, password: str, roles: Optional[List[str]] = None) -> Credential:
        data = self._read()
        if username in data["credentials"]:
            raise ValueError(f"user '{username}' already exists")
        salt = secrets.token_hex(16)
        cred = Credential(
            username=username,
            password_hash=self._hash_password(password, salt),
            salt=salt,
            api_token=secrets.token_urlsafe(32),
            created_at=time.time(),
            roles=roles or ["user"],
        )
        data["credentials"][username] = cred.to_dict()
        self._write(data)
        return cred

    def verify_password(self, username: str, password: str) -> Optional[Credential]:
        data = self._read()
        raw = data["credentials"].get(username)
        if raw is None:
            return None
        cred = Credential.from_dict(raw)
        if self._hash_password(password, cred.salt) != cred.password_hash:
            return None
        cred.last_login_at = time.time()
        data["credentials"][username] = cred.to_dict()
        self._write(data)
        return cred

    def verify_token(self, token: str) -> Optional[Credential]:
        data = self._read()
        for raw in data["credentials"].values():
            if raw["api_token"] == token:
                return Credential.from_dict(raw)
        return None

    def get(self, username: str) -> Optional[Credential]:
        data = self._read()
        raw = data["credentials"].get(username)
        return Credential.from_dict(raw) if raw else None

    def list_users(self) -> List[str]:
        return list(self._read()["credentials"].keys())