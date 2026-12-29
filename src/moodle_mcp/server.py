"""MCP server (stdio). Every tool is read-only."""
from __future__ import annotations

import json

from mcp.server.fastmcp import FastMCP

from . import service
from .client import MoodleClient, MoodleError, load_config

mcp = FastMCP("moodle")
_client: MoodleClient | None = None


def _c() -> MoodleClient:
    global _client
    if _client is None:
        _client = MoodleClient(load_config())
    return _client


def _run(fn, *a, **k) -> str:
    try:
        return json.dumps(fn(_c(), *a, **k), ensure_ascii=False, indent=2)
    except MoodleError as e:
        return f"Moodle error: {e}"


@mcp.tool()
def list_courses() -> str:
    """List the courses the user is enrolled in, with progress."""
    return _run(service.courses)


@mcp.tool()
def pending_assignments(days: int = 14, include_overdue: bool = False, only_unsubmitted: bool = True) -> str:
    """Assignments due in the next `days` days (soonest first) with submission status and link.
    Set include_overdue to also see assignments whose due date already passed."""
    return _run(service.pending_assignments, days=max(1, min(days, 365)), include_overdue=include_overdue,
                only_unsubmitted=only_unsubmitted)


@mcp.tool()
def course_grades(course_id: int) -> str:
    """Grades of the user in one course (use list_courses to find the id)."""
    return _run(service.grades, course_id=course_id)


@mcp.tool()
def course_contents(course_id: int) -> str:
    """Sections, activities and file names of one course."""
    return _run(service.course_contents, course_id=course_id)


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
