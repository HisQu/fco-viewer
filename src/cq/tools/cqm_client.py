"""Minimal CQ Manager API client.

Credentials come from the environment (CQM_URL, CQM_ADMIN_EMAIL, CQM_ADMIN_PW) or,
if CQM_ENV points to a KEY=VALUE file, from that file. Never commit credentials.
"""
import json
import os
import urllib.error
import urllib.request
from pathlib import Path


def load_env():
    env = dict(os.environ)
    if path := env.get("CQM_ENV"):
        for line in Path(path).read_text().splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                key, value = line.split("=", 1)
                env.setdefault(key.strip(), value.strip())
    return env


class CQM:
    def __init__(self, base_url, token=None):
        self.base = base_url.rstrip("/")
        self.token = token

    def request(self, method, path, body=None):
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(self.base + path, data=data, method=method)
        req.add_header("Content-Type", "application/json")
        req.add_header("Accept", "application/json")
        if self.token:
            # The login token is used verbatim, as the web frontend does.
            req.add_header("Authorization", self.token)
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                raw = resp.read()
                return json.loads(raw) if raw else None
        except urllib.error.HTTPError as e:
            raise RuntimeError(f"{method} {path} → {e.code}: {e.read().decode(errors='replace')[:500]}") from None

    get = lambda self, path: self.request("GET", path)
    post = lambda self, path, body: self.request("POST", path, body)
    put = lambda self, path, body=None: self.request("PUT", path, body)

    def login(self, email, password):
        access = self.post("/users/login", {"email": email, "password": password})
        self.token = access["token"]
        return access

    @classmethod
    def as_admin(cls):
        env = load_env()
        client = cls(env["CQM_URL"])
        client.login(env["CQM_ADMIN_EMAIL"], env["CQM_ADMIN_PW"])
        return client
