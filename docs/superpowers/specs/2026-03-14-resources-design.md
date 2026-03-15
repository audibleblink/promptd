# MCP Resources Design Spec

## Overview

Add MCP Resources support to promptd. Resources are named, readable blobs that agents can fetch on demand. Two types are supported:

- **Static files**: any file in `resources/` is read and returned as-is
- **Dynamic scripts**: `.sh` files are executed; stdout is returned as the resource content

The design mirrors the existing prompts implementation: a directory of files, a loader module, registration in the server, and hot-reload via filesystem watcher.

## Directory Layout

```
~/.config/promptd/
├── prompts/                    # existing
│   └── commit.md
└── resources/                  # new
    ├── git-status.sh           # dynamic: executed, stdout = content
    ├── coding-guidelines.md    # static: served as-is
    └── schema.json             # static: served as-is
```

The `resources/` directory defaults to `~/.config/promptd/resources/`. Overridable via:

- CLI: `--resources-dir`
- Env: `PROMPTD_RESOURCES_DIR`

If the directory does not exist on startup, it is created (same behavior as prompts).

## URI Scheme

```
resource://promptd/{filename}
```

Examples:

- `resource://promptd/git-status.sh` → executes script, returns stdout
- `resource://promptd/coding-guidelines.md` → reads file, returns content
- `resource://promptd/schema.json` → reads file, returns content

MIME type is inferred from file extension:

| Extension | MIME type |
|-----------|-----------|
| `.md`, `.txt`, `.sh` | `text/plain` |
| `.json` | `application/json` |
| `.yaml`, `.yml` | `text/yaml` |
| Other | `text/plain` |

## Architecture

### New module: `resource_loader.py`

Mirrors `prompt_loader.py`.

- `load_resource(filepath: Path) -> dict | None` — returns a resource dict with keys: `name`, `uri`, `mime_type`, `is_script`. Returns `None` if the file is unreadable (logs warning, skips).
- `load_all_resources(directory: Path) -> list[dict]` — globs all files (no extension filter), returns list of resource dicts. Creates directory if missing.

### Changes to `server.py`

- New `--resources-dir` CLI arg and `PROMPTD_RESOURCES_DIR` env var
- `_register_resource(mcp, resource_data)` — registers each resource with FastMCP:
  - Static: handler reads and returns file content
  - Script: handler runs `.sh` via `subprocess.run` (5s timeout), returns stdout
- Second watcher (or generalized `PromptWatcher`) on `resources/` dir — on any file change, clears and re-registers all resources, sends `notifications/resources/list_changed`

### Watcher strategy

Reuse `PromptWatcher` class with a different directory and callback. The class already accepts an `on_change` async callback — no changes needed to `watcher.py`.

## Error Handling

| Failure | Behavior |
|---------|----------|
| Script exits non-zero | Log warning, return stderr/error message as resource content |
| Script times out (5s) | Log warning, return timeout message as resource content |
| Static file unreadable | Log warning, skip registration |
| Missing resources dir | Create on startup |

Scripts never crash the server. Errors surface as resource content so agents see something useful.

## Example Resources

| File | Type | Agent receives |
|------|------|----------------|
| `git-status.sh` | dynamic | `git status` output |
| `env.sh` | dynamic | Filtered environment variables |
| `coding-guidelines.md` | static | Personal coding standards |
| `schema.json` | static | JSON schema for a project |
| `architecture.md` | static | High-level architecture notes |
| `agent-rules.md` | static | Rules/constraints for agents |

## What Agents See

- `resources/list` → all resources with URI, name, MIME type
- `resources/read` → file content or script stdout
- `notifications/resources/list_changed` → when files change on disk

## What Agents Don't See

- No tools
- Script source code (only stdout is returned)
- Internal errors beyond a human-readable message
