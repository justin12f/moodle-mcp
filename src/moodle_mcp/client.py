"""Minimal read-only client for the Moodle Web Services REST API (standard library only)."""
from __future__ import annotations

import json
import os
import tomllib
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from pathlib import Path


class ConfigError(Exception):
    pass


class MoodleError(Exception):
    pass


@dataclass(frozen=True)
class Config:
    url: str
    token: str = ""

    def __repr__(self) -> str:  # never print the token
        return f"Config(url={self.url!r}, token=***)"


def _default_config_path() -> Path:
    base = os.environ.get("XDG_CONFIG_HOME") or str(Path.home() / ".config")
    return Path(base) / "moodle-mcp" / "config.toml"


def load_config() -> Config:
    """URL and token come from MOODLE_URL / MOODLE_TOKEN, or from a TOML file outside the repo
    (MOODLE_MCP_CONFIG, default ~/.config/moodle-mcp/config.toml with keys `url` and `token`)."""
    url, token = os.environ.get("MOODLE_URL", ""), os.environ.get("MOODLE_TOKEN", "")
    if not (url and token):
        path = Path(os.environ.get("MOODLE_MCP_CONFIG") or _default_config_path())
        if path.is_file():
            data = tomllib.loads(path.read_text(encoding="utf-8"))
            url, token = url or data.get("url", ""), token or data.get("token", "")
    if not (url and token):
        raise ConfigError("Set MOODLE_URL and MOODLE_TOKEN, or create ~/.config/moodle-mcp/config.toml "
                          "with `url` and `token` (see the README).")
    url = url.strip().rstrip("/")
    if not url.startswith("https://") and not url.startswith("http://localhost"):
        raise ConfigError("MOODLE_URL must start with https:// (the token is sent on every request).")
    return Config(url, token.strip())


def _post(url: str, data: dict) -> object:
    body = urllib.parse.urlencode(data).encode()
    req = urllib.request.Request(url, data=body, headers={"User-Agent": "moodle-mcp"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        raise MoodleError(f"Moodle answered HTTP {e.code}") from None
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as e:
        raise MoodleError(f"Could not reach Moodle: {type(e).__name__}") from None


def _flatten(params: dict) -> dict:
    out: dict = {}
    for k, v in params.items():
        if isinstance(v, (list, tuple)):
            for i, item in enumerate(v):
                out[f"{k}[{i}]"] = item
        elif v is not None:
            out[k] = v
    return out


class MoodleClient:
    def __init__(self, config: Config, transport=_post):
        self.config = config
        self._transport = transport

    def call(self, function: str, **params):
        data = {"wstoken": self.config.token, "wsfunction": function, "moodlewsrestformat": "json", **_flatten(params)}
        result = self._transport(f"{self.config.url}/webservice/rest/server.php", data)
        if isinstance(result, dict) and "exception" in result:
            raise MoodleError(f"{result.get('errorcode', 'error')}: {result.get('message', '')}")
        return result
