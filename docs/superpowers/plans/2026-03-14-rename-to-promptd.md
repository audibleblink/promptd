# Rename blink-mcp to promptd Implementation Plan

> **For agentic workers:** REQUIRED: Use superpowers:subagent-driven-development (if subagents available) or superpowers:executing-plans to implement this plan. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Rename all references to `blink-mcp` across the codebase and filesystem to `promptd`.

**Architecture:** Manual find-and-replace across 3 source files, followed by a filesystem rename of the project directory. No logic changes — only string/identifier updates.

**Tech Stack:** Python, pyproject.toml, uv, git

**Spec:** `docs/superpowers/specs/2026-03-14-rename-to-promptd-design.md`

---

## Chunk 1: Rename strings in source files

### Task 1: Update pyproject.toml

**Files:**
- Modify: `pyproject.toml`

- [ ] **Step 1: Edit pyproject.toml**

  Change:
  ```toml
  name = "blink-mcp"
  ```
  To:
  ```toml
  name = "promptd"
  ```

  Change:
  ```toml
  blink-mcp = "server:main"
  ```
  To:
  ```toml
  promptd = "server:main"
  ```

- [ ] **Step 2: Verify**

  Run: `grep -n "blink-mcp" pyproject.toml`
  Expected: no output

- [ ] **Step 3: Commit**

  ```bash
  git add pyproject.toml
  git commit -m "chore: rename package from blink-mcp to promptd in pyproject.toml"
  ```

---

### Task 2: Update server.py

**Files:**
- Modify: `server.py`

- [ ] **Step 1: Update module docstring** (line 1)

  Change:
  ```python
  """blink-mcp: MCP prompt server for syncing slash commands across coding agents."""
  ```
  To:
  ```python
  """promptd: MCP prompt server for syncing slash commands across coding agents."""
  ```

- [ ] **Step 2: Update DEFAULT_PROMPTS_DIR** (line 18)

  Change:
  ```python
  DEFAULT_PROMPTS_DIR = Path.home() / ".config" / "blink-mcp" / "prompts"
  ```
  To:
  ```python
  DEFAULT_PROMPTS_DIR = Path.home() / ".config" / "promptd" / "prompts"
  ```

- [ ] **Step 3: Update env var name** (line 25)

  Change:
  ```python
  os.environ.get("BLINK_MCP_PROMPTS_DIR", str(DEFAULT_PROMPTS_DIR))
  ```
  To:
  ```python
  os.environ.get("PROMPTD_PROMPTS_DIR", str(DEFAULT_PROMPTS_DIR))
  ```

- [ ] **Step 4: Update FastMCP server name** (line 60)

  Change:
  ```python
  mcp = FastMCP("blink-mcp", lifespan=app_lifespan)
  ```
  To:
  ```python
  mcp = FastMCP("promptd", lifespan=app_lifespan)
  ```

- [ ] **Step 5: Update argparse description** (line 102)

  Change:
  ```python
  parser = argparse.ArgumentParser(description="blink-mcp prompt server")
  ```
  To:
  ```python
  parser = argparse.ArgumentParser(description="promptd prompt server")
  ```

- [ ] **Step 6: Update --prompts-dir help text** (line 107)

  Change:
  ```python
  help="Path to prompts directory (default: ~/.config/blink-mcp/prompts/)",
  ```
  To:
  ```python
  help="Path to prompts directory (default: ~/.config/promptd/prompts/)",
  ```

- [ ] **Step 7: Verify no blink-mcp strings remain in server.py**

  Run: `grep -n "blink-mcp\|BLINK_MCP" server.py`
  Expected: no output

- [ ] **Step 8: Run tests**

  Run: `uv run pytest`
  Expected: all tests pass

- [ ] **Step 9: Commit**

  ```bash
  git add server.py
  git commit -m "chore: rename blink-mcp to promptd in server.py"
  ```

---

### Task 3: Update opencode.jsonc

**Files:**
- Modify: `opencode.jsonc`

- [ ] **Step 1: Update project path in uv command**

  Change:
  ```jsonc
  "command": ["uv", "run", "--project", "/Users/blink/Code/blink-mcp", "python", "server.py"],
  ```
  To:
  ```jsonc
  "command": ["uv", "run", "--project", "/Users/blink/Code/promptd", "python", "server.py"],
  ```

  > Note: This path will only be correct after the directory rename in Task 4.

- [ ] **Step 2: Verify**

  Run: `grep -n "blink-mcp" opencode.jsonc`
  Expected: no output

- [ ] **Step 3: Commit**

  ```bash
  git add opencode.jsonc
  git commit -m "chore: update opencode.jsonc path to promptd"
  ```

---

### Task 4: Final grep check across all files

- [ ] **Step 1: Confirm no remaining blink-mcp references**

  Run: `grep -rn "blink.mcp\|BLINK_MCP" --include="*.py" --include="*.toml" --include="*.jsonc" --include="*.md" .`
  Expected: only the design spec and plan files (which document the old name for historical context) — no source file hits

---

## Chunk 2: Rename the filesystem directory

### Task 5: Rename the project directory

> **Important:** This must be done from outside the project directory. The git history is fully preserved — `mv` on the parent folder does not affect git objects.

- [ ] **Step 1: Move to parent directory and rename**

  ```bash
  cd /Users/blink/Code
  mv blink-mcp promptd
  ```

- [ ] **Step 2: Verify git still works**

  ```bash
  cd /Users/blink/Code/promptd
  git status
  git log --oneline -3
  ```
  Expected: clean working tree, history intact

- [ ] **Step 3: Run tests from new location**

  ```bash
  cd /Users/blink/Code/promptd
  uv run pytest
  ```
  Expected: all tests pass

- [ ] **Step 4: Verify the MCP server starts**

  ```bash
  cd /Users/blink/Code/promptd
  uv run python server.py --help
  ```
  Expected: shows `promptd prompt server` in the description

---

**Done.** The project is fully renamed to `promptd`. Any external configs referencing the old path (shell profiles, other MCP configs) will need to be updated manually by the user.
