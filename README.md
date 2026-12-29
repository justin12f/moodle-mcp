# moodle-mcp

A **read-only** [MCP](https://modelcontextprotocol.io) server for Moodle. It lets Claude (or any MCP client) see your
courses, your **pending assignments with due dates**, your grades and the contents of a course, so no deadline slips by.

It uses Moodle's standard Web Services API with **your own token**. It can't submit, edit or delete anything.

## Tools

| Tool | What it returns |
|---|---|
| `list_courses` | Your courses with progress |
| `pending_assignments(days=14, include_overdue=False, only_unsubmitted=True)` | Assignments due soon, soonest first, with submission status and link |
| `course_grades(course_id)` | Your grades in a course |
| `course_contents(course_id)` | Sections, activities and file names of a course |

## Install

```bash
uvx --from git+https://github.com/justin12f/moodle-mcp moodle-mcp   # once the repository is public
# from a local clone:
uv run --directory /path/to/moodle-mcp moodle-mcp
```

Add it to Claude Code:

```bash
claude mcp add moodle -- uvx --from git+https://github.com/justin12f/moodle-mcp moodle-mcp
```

## Configure (the token never goes in the code)

1. In Moodle: **Profile → Preferences → Security keys**, copy the token of the *Moodle mobile web service*
   (or ask your admin to enable web services). Use `https://`.
2. Give the server the URL and token, either with environment variables:

   ```bash
   export MOODLE_URL=https://campus.your-university.edu
   export MOODLE_TOKEN=...
   ```

   or with a file outside any repository, `~/.config/moodle-mcp/config.toml` (`chmod 600`):

   ```toml
   url = "https://campus.your-university.edu"
   token = "..."
   ```

Some institutions disable the mobile service or hide the security keys page; then an admin has to enable it.

## Development

```bash
uv venv && uv pip install -e . pytest && .venv/bin/python -m pytest
```

Tests use a fake transport, no network. License: MIT.

---

## En español

Servidor MCP **de solo lectura** para Moodle: tus cursos, tareas pendientes con fecha de entrega, calificaciones y
contenidos. Usa tu propio token de Moodle (Perfil → Preferencias → Claves de seguridad) y las variables
`MOODLE_URL` y `MOODLE_TOKEN`, o un archivo `~/.config/moodle-mcp/config.toml`. Nunca guardes el token en el código.
