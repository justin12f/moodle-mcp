"""Read-only operations over Moodle, returning plain JSON-friendly data."""
from __future__ import annotations

import html
import re
import time
from datetime import datetime, timezone

from .client import MoodleClient, MoodleError

_TAGS = re.compile(r"<[^>]+>")


def _text(s: str | None) -> str:
    return html.unescape(_TAGS.sub("", s or "")).strip()


def _iso(ts: int) -> str:
    return datetime.fromtimestamp(ts, tz=timezone.utc).isoformat(timespec="minutes")


def _user_id(client: MoodleClient) -> int:
    return int(client.call("core_webservice_get_site_info")["userid"])


def courses(client: MoodleClient) -> list[dict]:
    now = time.time()
    raw = client.call("core_enrol_get_users_courses", userid=_user_id(client))
    return [{"id": c["id"], "name": c.get("fullname", ""), "short_name": c.get("shortname", ""),
             "progress_percent": c.get("progress"), "ended": bool(c.get("enddate")) and c["enddate"] < now}
            for c in raw]


def _submission_status(client: MoodleClient, assign_id: int) -> str:
    try:
        st = client.call("mod_assign_get_submission_status", assignid=assign_id)
        return (st.get("lastattempt", {}).get("submission") or {}).get("status", "unknown")
    except MoodleError:
        return "unknown"


def pending_assignments(client: MoodleClient, days: int = 14, include_overdue: bool = False,
                        only_unsubmitted: bool = False, now: float | None = None) -> list[dict]:
    """Assignments due within ``days`` days (and, if asked, already overdue), soonest first."""
    now = time.time() if now is None else now
    cs = {c["id"]: c["name"] for c in courses(client) if not c["ended"]}
    if not cs:
        return []
    raw = client.call("mod_assign_get_assignments", courseids=list(cs))
    limit = now + days * 86400
    out = []
    for block in raw.get("courses", []):
        for a in block.get("assignments", []):
            due = a.get("duedate") or 0
            if not due or due > limit or (due < now and not include_overdue):
                continue
            status = _submission_status(client, a["id"])
            if only_unsubmitted and status == "submitted":
                continue
            out.append({"id": a["id"], "name": a.get("name", ""), "course": cs.get(a.get("course", block["id"]), ""),
                        "due_ts": due, "due_iso": _iso(due), "overdue": due < now, "submission_status": status,
                        "url": f"{client.config.url}/mod/assign/view.php?id={a['cmid']}"})
    return sorted(out, key=lambda x: x["due_ts"])


def grades(client: MoodleClient, course_id: int) -> list[dict]:
    raw = client.call("gradereport_user_get_grade_items", courseid=course_id, userid=_user_id(client))
    out = []
    for ug in raw.get("usergrades", []):
        for it in ug.get("gradeitems", []):
            name = it.get("itemname") or ("Course total" if it.get("itemtype") == "course" else "(unnamed)")
            out.append({"item": name, "grade": it.get("gradeformatted"), "max": it.get("grademax"),
                        "percentage": it.get("percentageformatted")})
    return out


def course_contents(client: MoodleClient, course_id: int) -> list[dict]:
    out = []
    for s in client.call("core_course_get_contents", courseid=course_id):
        mods = [{"name": m.get("name", ""), "type": m.get("modname", ""), "url": m.get("url"),
                 "files": [f.get("filename") for f in m.get("contents", []) if f.get("filename")]}
                for m in s.get("modules", [])]
        out.append({"section": s.get("name", ""), "summary": _text(s.get("summary")), "modules": mods})
    return out
