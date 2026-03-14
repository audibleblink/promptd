# Design: Rename project from blink-mcp to promptd

**Date:** 2026-03-14  
**Status:** Approved

## Summary

Rename all references to `blink-mcp` across the codebase, metadata, and filesystem to `promptd`.

## Scope

Full rename: package name, CLI entrypoint, FastMCP server name, config directory default path, env var, and the git repository folder on disk.

## Changes

### `pyproject.toml`
- `name = "blink-mcp"` → `name = "promptd"`
- Entry point key: `blink-mcp = "server:main"` → `promptd = "server:main"`

### `server.py`
- Module docstring: `blink-mcp:` → `promptd:`
- `FastMCP("blink-mcp", ...)` → `FastMCP("promptd", ...)`
- `DEFAULT_PROMPTS_DIR`: `~/.config/blink-mcp/prompts` → `~/.config/promptd/prompts`
- Env var: `BLINK_MCP_PROMPTS_DIR` → `PROMPTD_PROMPTS_DIR`
- `argparse` description: `"blink-mcp prompt server"` → `"promptd prompt server"`
- Help text for `--prompts-dir`: update default path reference

### `opencode.jsonc`
- Update project path in the `uv run` command from `/Users/blink/Code/blink-mcp` → `/Users/blink/Code/promptd`

### Filesystem
- Rename directory: `blink-mcp/` → `promptd/` via `mv` (git history preserved)

## Approach

Option A: Manual find-and-replace. Edit each file directly with targeted replacements, followed by a grep pass to confirm no `blink-mcp` strings remain.

## Out of Scope

- No migration fallback for old config dir
- No deprecation notice for old env var
- No logic changes
