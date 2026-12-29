from moodle_mcp.client import Config, MoodleClient
from moodle_mcp import service

NOW = 1_800_000_000
DAY = 86400


def make(extra=None):
    r = {
        "core_webservice_get_site_info": {"userid": 7, "fullname": "Ana", "sitename": "Campus"},
        "core_enrol_get_users_courses": [
            {"id": 1, "fullname": "Cálculo", "shortname": "CAL", "progress": 40.0, "enddate": 0},
            {"id": 2, "fullname": "Física", "shortname": "FIS", "progress": None, "enddate": 0},
        ],
        "mod_assign_get_assignments": {"courses": [
            {"id": 1, "assignments": [
                {"id": 10, "name": "Tarea 1", "duedate": NOW + 2 * DAY, "cmid": 55, "course": 1},
                {"id": 11, "name": "Vieja", "duedate": NOW - DAY, "cmid": 56, "course": 1},
                {"id": 12, "name": "Sin fecha", "duedate": 0, "cmid": 57, "course": 1},
            ]},
            {"id": 2, "assignments": [{"id": 20, "name": "Lab", "duedate": NOW + 40 * DAY, "cmid": 60, "course": 2}]},
        ]},
        "mod_assign_get_submission_status": lambda d: {
            "lastattempt": {"submission": {"status": "submitted" if d["assignid"] == 10 else "new"}}},
    }
    r.update(extra or {})
    return MoodleClient(Config("https://m.example.edu", "T"), transport=lambda u, d: (
        r[d["wsfunction"]](d) if callable(r[d["wsfunction"]]) else r[d["wsfunction"]]))


def test_courses():
    out = service.courses(make())
    assert out[0] == {"id": 1, "name": "Cálculo", "short_name": "CAL", "progress_percent": 40.0, "ended": False}


def test_pending_assignments_window_and_status():
    out = service.pending_assignments(make(), days=14, now=NOW)
    assert [a["name"] for a in out] == ["Tarea 1"]  # no vencida, sin fecha ni lejana
    assert out[0]["course"] == "Cálculo" and out[0]["submission_status"] == "submitted"
    assert out[0]["due_iso"].startswith("2027-") or out[0]["due_iso"].startswith("2026-")
    assert out[0]["url"] == "https://m.example.edu/mod/assign/view.php?id=55"


def test_pending_includes_overdue_when_asked():
    out = service.pending_assignments(make(), days=14, include_overdue=True, now=NOW)
    assert [a["name"] for a in out] == ["Vieja", "Tarea 1"]


def test_pending_hides_already_submitted_when_asked():
    out = service.pending_assignments(make(), days=14, only_unsubmitted=True, now=NOW)
    assert out == []


def test_grades():
    r = {"gradereport_user_get_grade_items": {"usergrades": [{"gradeitems": [
        {"itemname": "Parcial", "gradeformatted": "8,0", "grademax": 10, "percentageformatted": "80 %"},
        {"itemname": None, "itemtype": "course", "gradeformatted": "8,0", "grademax": 10, "percentageformatted": "80 %"}]}]}}
    out = service.grades(make(r), course_id=1)
    assert out[0] == {"item": "Parcial", "grade": "8,0", "max": 10, "percentage": "80 %"}
    assert out[1]["item"] == "Course total"


def test_course_contents_trims_and_links():
    r = {"core_course_get_contents": [{"name": "Tema 1", "summary": "<p>Intro</p>", "modules": [
        {"name": "PDF", "modname": "resource", "url": "https://m.example.edu/mod/resource/view.php?id=1",
         "contents": [{"fileurl": "https://m.example.edu/pluginfile.php/1/x.pdf?forcedownload=1", "filename": "x.pdf"}]}]}]}
    out = service.course_contents(make(r), course_id=1)
    assert out[0]["section"] == "Tema 1" and out[0]["summary"] == "Intro"
    m = out[0]["modules"][0]
    assert m["type"] == "resource" and m["files"] == ["x.pdf"] and "token" not in str(out).lower()
