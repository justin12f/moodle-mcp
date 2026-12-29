import json
import pytest
from moodle_mcp.client import Config, ConfigError, MoodleClient, MoodleError, load_config


def fake(responses, calls=None):
    def transport(url, data):
        if calls is not None:
            calls.append((url, data))
        r = responses[data["wsfunction"]]
        return r(data) if callable(r) else r
    return transport


def client(responses, calls=None):
    return MoodleClient(Config("https://m.example.edu", "TOKEN"), transport=fake(responses, calls))


def test_config_from_env(monkeypatch):
    monkeypatch.setenv("MOODLE_URL", "https://m.example.edu/")
    monkeypatch.setenv("MOODLE_TOKEN", "abc")
    c = load_config()
    assert c.url == "https://m.example.edu" and c.token == "abc"


def test_config_from_file_outside_repo(monkeypatch, tmp_path):
    f = tmp_path / "c.toml"
    f.write_text('url = "https://x.edu"\ntoken = "t"\n')
    monkeypatch.delenv("MOODLE_URL", raising=False)
    monkeypatch.delenv("MOODLE_TOKEN", raising=False)
    monkeypatch.setenv("MOODLE_MCP_CONFIG", str(f))
    assert load_config() == Config("https://x.edu", "t")


def test_config_missing(monkeypatch, tmp_path):
    for v in ("MOODLE_URL", "MOODLE_TOKEN"):
        monkeypatch.delenv(v, raising=False)
    monkeypatch.setenv("MOODLE_MCP_CONFIG", str(tmp_path / "nope.toml"))
    with pytest.raises(ConfigError):
        load_config()


def test_config_rejects_plain_http(monkeypatch):
    monkeypatch.setenv("MOODLE_URL", "http://m.example.edu")
    monkeypatch.setenv("MOODLE_TOKEN", "abc")
    with pytest.raises(ConfigError):
        load_config()


def test_call_sends_token_and_flattens_lists():
    calls = []
    c = client({"core_enrol_get_users_courses": []}, calls)
    c.call("core_enrol_get_users_courses", userid=7, courseids=[1, 2])
    url, data = calls[0]
    assert url == "https://m.example.edu/webservice/rest/server.php"
    assert data["wstoken"] == "TOKEN" and data["moodlewsrestformat"] == "json"
    assert data["userid"] == 7 and data["courseids[0]"] == 1 and data["courseids[1]"] == 2


def test_moodle_error_is_raised_without_token():
    c = client({"x": {"exception": "moodle_exception", "errorcode": "invalidtoken", "message": "Invalid token"}})
    with pytest.raises(MoodleError) as e:
        c.call("x")
    assert "invalidtoken" in str(e.value) and "TOKEN" not in str(e.value)
