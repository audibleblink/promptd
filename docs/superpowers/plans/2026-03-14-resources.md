# MCP Resources Implementation Plan

> **For agentic workers:** REQUIRED: Use superpowers:subagent-driven-development (if subagents available) or superpowers:executing-plans to implement this plan. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add MCP Resources support to promptd — static files served as-is, `.sh` scripts executed with stdout returned as content, both hot-reloading on filesystem changes.

**Architecture:** A new `resource_loader.py` mirrors `prompt_loader.py`. `server.py` gains a `--resources-dir` arg, a `_register_resource()` function, and a second `PromptWatcher` instance on the resources directory. The existing `PromptWatcher` class is reused unchanged — it already accepts any directory and callback.

**Tech Stack:** Python 3.11+, FastMCP (`mcp[cli]`), `watchfiles`, `subprocess` (stdlib), `mimetypes` (stdlib).

---

## Chunk 1: resource_loader

### Task 1: `resource_loader.py` — single file loader

**Files:**
- Create: `resource_loader.py`
- Create: `tests/test_resource_loader.py`

- [ ] **Step 1: Write failing tests for `load_resource`**

```python
# tests/test_resource_loader.py
"""Tests for resource_loader module."""

import pytest
from resource_loader import load_resource, load_all_resources


class TestLoadResource:
    def test_loads_static_file(self, tmp_path):
        """A .md file is returned as a static resource."""
        f = tmp_path / "guidelines.md"
        f.write_text("# My Guidelines\n")
        result = load_resource(f)
        assert result["name"] == "guidelines.md"
        assert result["uri"] == "resource://promptd/guidelines.md"
        assert result["mime_type"] == "text/plain"
        assert result["is_script"] is False

    def test_loads_json_file(self, tmp_path):
        """A .json file gets application/json MIME type."""
        f = tmp_path / "schema.json"
        f.write_text('{"key": "value"}\n')
        result = load_resource(f)
        assert result["mime_type"] == "application/json"
        assert result["is_script"] is False

    def test_loads_script_file(self, tmp_path):
        """A .sh file is marked as a script."""
        f = tmp_path / "git-status.sh"
        f.write_text("#!/bin/sh\ngit status\n")
        result = load_resource(f)
        assert result["name"] == "git-status.sh"
        assert result["uri"] == "resource://promptd/git-status.sh"
        assert result["mime_type"] == "text/plain"
        assert result["is_script"] is True

    def test_unknown_extension_defaults_to_text_plain(self, tmp_path):
        """Files with unknown extensions get text/plain."""
        f = tmp_path / "notes.xyz"
        f.write_text("some notes\n")
        result = load_resource(f)
        assert result["mime_type"] == "text/plain"

    def test_returns_none_on_unreadable_file(self, tmp_path):
        """Unreadable file returns None."""
        f = tmp_path / "ghost.md"
        # File doesn't exist
        result = load_resource(f)
        assert result is None


class TestLoadAllResources:
    def test_loads_multiple_files(self, tmp_path):
        """Loads all files from a directory."""
        (tmp_path / "a.md").write_text("# A\n")
        (tmp_path / "b.sh").write_text("#!/bin/sh\necho hi\n")
        results = load_all_resources(tmp_path)
        assert len(results) == 2
        names = {r["name"] for r in results}
        assert names == {"a.md", "b.sh"}

    def test_empty_directory(self, tmp_path):
        """Empty directory returns empty list."""
        results = load_all_resources(tmp_path)
        assert results == []

    def test_creates_directory_if_missing(self, tmp_path):
        """Missing directory is created and empty list returned."""
        missing = tmp_path / "resources"
        results = load_all_resources(missing)
        assert results == []
        assert missing.exists()
```

- [ ] **Step 2: Run tests to confirm they fail**

```bash
uv run pytest tests/test_resource_loader.py -v
```

Expected: `ModuleNotFoundError: No module named 'resource_loader'`

- [ ] **Step 3: Implement `resource_loader.py`**

```python
"""Load and register resource files from a directory."""

import logging
import mimetypes
from pathlib import Path

logger = logging.getLogger(__name__)

# Ensure .sh is text/plain (mimetypes may not know it)
mimetypes.add_type("text/plain", ".sh")
mimetypes.add_type("text/yaml", ".yaml")
mimetypes.add_type("text/yaml", ".yml")


def load_resource(filepath: Path) -> dict | None:
    """Load a single resource file.

    Returns a dict with keys: name, uri, mime_type, is_script.
    Returns None if the file cannot be read.
    """
    filepath = Path(filepath)
    if not filepath.exists():
        logger.warning("Skipping missing resource file: %s", filepath)
        return None

    name = filepath.name
    uri = f"resource://promptd/{name}"
    mime_type, _ = mimetypes.guess_type(filepath.name)
    if mime_type is None:
        mime_type = "text/plain"
    is_script = filepath.suffix == ".sh"

    return {
        "name": name,
        "uri": uri,
        "mime_type": mime_type,
        "is_script": is_script,
    }


def load_all_resources(directory: Path) -> list[dict]:
    """Load all resource files from a directory.

    Creates the directory if it doesn't exist.
    Returns a list of resource dicts.
    """
    directory = Path(directory)
    if not directory.exists():
        logger.info("Creating resources directory: %s", directory)
        directory.mkdir(parents=True, exist_ok=True)
        return []

    resources = []
    for filepath in sorted(directory.iterdir()):
        if filepath.is_file():
            resource = load_resource(filepath)
            if resource is not None:
                resources.append(resource)

    return resources
```

- [ ] **Step 4: Run tests to confirm they pass**

```bash
uv run pytest tests/test_resource_loader.py -v
```

Expected: all tests PASS.

- [ ] **Step 5: Commit**

```bash
git add resource_loader.py tests/test_resource_loader.py
git commit -m "feat: add resource_loader module"
```

---

## Chunk 2: server integration

### Task 2: Register resources in `server.py`

**Files:**
- Modify: `server.py`
- Modify: `tests/test_server.py`

- [ ] **Step 1: Write failing tests for resource registration**

Add to `tests/test_server.py`:

```python
import pytest
from pathlib import Path


@pytest.fixture
def resources_dir(tmp_path):
    """Create a temp directory with test resource files."""
    (tmp_path / "notes.md").write_text("# Architecture Notes\n")
    script = tmp_path / "info.sh"
    script.write_text("#!/bin/sh\necho 'hello from script'\n")
    script.chmod(0o755)
    return tmp_path


@pytest.fixture
def server_with_resources(prompts_dir, resources_dir):
    """Server with both prompts and resources dirs."""
    from server import create_server
    return create_server(prompts_dir=prompts_dir, resources_dir=resources_dir)


@pytest.mark.anyio
async def test_list_resources(server_with_resources):
    """Server lists all loaded resources."""
    resources = await server_with_resources.list_resources()
    uris = {str(r.uri) for r in resources}
    assert "resource://promptd/notes.md" in uris
    assert "resource://promptd/info.sh" in uris


@pytest.mark.anyio
async def test_read_static_resource(server_with_resources):
    """Reading a static resource returns file content."""
    result = await server_with_resources.read_resource("resource://promptd/notes.md")
    assert "Architecture Notes" in result


@pytest.mark.anyio
async def test_read_script_resource(server_with_resources):
    """Reading a script resource returns its stdout."""
    result = await server_with_resources.read_resource("resource://promptd/info.sh")
    assert "hello from script" in result


@pytest.mark.anyio
async def test_read_nonexistent_resource(server_with_resources):
    """Reading a resource that doesn't exist raises an error."""
    with pytest.raises(Exception):
        await server_with_resources.read_resource("resource://promptd/nonexistent.md")
```

- [ ] **Step 2: Run tests to confirm they fail**

```bash
uv run pytest tests/test_server.py -v -k "resource"
```

Expected: `TypeError: create_server() got an unexpected keyword argument 'resources_dir'`

- [ ] **Step 3: Update `server.py` to support resources**

Add imports at top:

```python
import mimetypes
import subprocess

from resource_loader import load_all_resources
```

Add `DEFAULT_RESOURCES_DIR` constant after `DEFAULT_PROMPTS_DIR`:

```python
DEFAULT_RESOURCES_DIR = Path.home() / ".config" / "promptd" / "resources"
```

Update `create_server` signature:

```python
def create_server(prompts_dir: Path | None = None, resources_dir: Path | None = None) -> FastMCP:
    """Create and configure the MCP server with prompts and resources from disk."""
    if prompts_dir is None:
        prompts_dir = Path(
            os.environ.get("PROMPTD_PROMPTS_DIR", str(DEFAULT_PROMPTS_DIR))
        )
    if resources_dir is None:
        resources_dir = Path(
            os.environ.get("PROMPTD_RESOURCES_DIR", str(DEFAULT_RESOURCES_DIR))
        )
    prompts_dir = Path(prompts_dir)
    resources_dir = Path(resources_dir)
```

Inside `app_lifespan`, add a resource reload callback and watcher after the existing prompt watcher setup:

```python
        async def on_resource_change() -> None:
            """Reload all resources and notify clients."""
            logger.info("Reloading resources from %s", resources_dir)
            new_resources = load_all_resources(resources_dir)
            server._resource_manager._resources.clear()
            for resource_data in new_resources:
                _register_resource(server, resource_data)
            try:
                ctx = server.get_context()
                await ctx.session.send_resource_list_changed()
            except LookupError:
                logger.debug("No active session to notify")

        resource_watcher = PromptWatcher(resources_dir, on_change=on_resource_change)
        resource_task = asyncio.create_task(resource_watcher.start())
```

And clean up the resource watcher in the `finally` block:

```python
        finally:
            watcher.stop()
            task.cancel()
            resource_watcher.stop()
            resource_task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass
            try:
                await resource_task
            except asyncio.CancelledError:
                pass
```

After the prompt registration loop, add resource registration:

```python
    resources = load_all_resources(resources_dir)
    for resource_data in resources:
        _register_resource(mcp, resource_data)
```

Add the `_register_resource` function:

```python
def _register_resource(mcp: FastMCP, resource_data: dict) -> None:
    """Register a single resource with the FastMCP server."""
    uri = resource_data["uri"]
    name = resource_data["name"]
    mime_type = resource_data["mime_type"]
    is_script = resource_data["is_script"]

    # Capture filepath for the closure — resolve from resource name
    # We need the actual filepath; store it in resource_data during loading.
    filepath = resource_data["filepath"]

    if is_script:
        @mcp.resource(uri, name=name, mime_type=mime_type)
        def script_handler() -> str:
            try:
                result = subprocess.run(
                    ["sh", str(filepath)],
                    capture_output=True,
                    text=True,
                    timeout=5,
                )
                if result.returncode != 0:
                    logger.warning("Script %s exited with code %d", filepath, result.returncode)
                    return result.stderr or f"Script exited with code {result.returncode}"
                return result.stdout
            except subprocess.TimeoutExpired:
                logger.warning("Script %s timed out", filepath)
                return f"Script timed out after 5 seconds"
    else:
        @mcp.resource(uri, name=name, mime_type=mime_type)
        def static_handler() -> str:
            return filepath.read_text()
```

Note: `resource_data` must include `filepath` — update `resource_loader.py` to include it.

- [ ] **Step 4: Update `resource_loader.py` to include `filepath`**

```python
    return {
        "name": name,
        "uri": uri,
        "mime_type": mime_type,
        "is_script": is_script,
        "filepath": filepath,  # add this line
    }
```

Also update `tests/test_resource_loader.py` to assert `filepath` is present:

```python
    def test_loads_static_file(self, tmp_path):
        ...
        assert result["filepath"] == f
```

- [ ] **Step 5: Run all tests**

```bash
uv run pytest -v
```

Expected: all tests PASS.

- [ ] **Step 6: Update `main()` to accept `--resources-dir`**

```python
def main():
    """Entry point: parse args and run the server."""
    parser = argparse.ArgumentParser(description="promptd prompt server")
    parser.add_argument(
        "--prompts-dir",
        type=Path,
        default=None,
        help="Path to prompts directory (default: ~/.config/promptd/prompts/)",
    )
    parser.add_argument(
        "--resources-dir",
        type=Path,
        default=None,
        help="Path to resources directory (default: ~/.config/promptd/resources/)",
    )
    args = parser.parse_args()

    server = create_server(args.prompts_dir, args.resources_dir)
    server.run(transport="stdio")
```

- [ ] **Step 7: Run all tests again to confirm nothing broken**

```bash
uv run pytest -v
```

Expected: all PASS.

- [ ] **Step 8: Commit**

```bash
git add server.py resource_loader.py tests/test_server.py tests/test_resource_loader.py
git commit -m "feat: add MCP Resources support with static files and shell scripts"
```

---

## Chunk 3: watcher generalization (optional cleanup)

### Task 3: Rename `PromptWatcher` to `FileWatcher` for clarity

**Files:**
- Modify: `watcher.py`
- Modify: `server.py`
- Modify: `tests/test_watcher.py`

This is optional but improves naming since the class now watches both prompts and resources. Only do this if the previous tasks are clean.

- [ ] **Step 1: Rename class and update docstring in `watcher.py`**

```python
class FileWatcher:
    """Watches a directory for file changes and triggers a callback."""
```

- [ ] **Step 2: Update all imports in `server.py` and `tests/test_watcher.py`**

In `server.py`:
```python
from watcher import FileWatcher
```
Replace all `PromptWatcher(` with `FileWatcher(`.

In `tests/test_watcher.py`:
```python
from watcher import FileWatcher
```
Replace `PromptWatcher(` with `FileWatcher(`.

- [ ] **Step 3: Also update the `.md` filter in `watcher.py`**

The current watcher filters to `.md` files only. Since it now watches `resources/` too (which has `.sh`, `.json`, etc.), remove the extension filter and trigger on any file change:

```python
    async def start(self) -> None:
        """Start watching for file changes."""
        logger.info("Watching for changes in: %s", self.directory)
        async for changes in awatch(self.directory, stop_event=self._stop_event):
            if changes:
                logger.info("Detected changes: %s", changes)
                await self.on_change()
```

- [ ] **Step 4: Run all tests**

```bash
uv run pytest -v
```

Expected: all PASS.

- [ ] **Step 5: Commit**

```bash
git add watcher.py server.py tests/test_watcher.py
git commit -m "refactor: rename PromptWatcher to FileWatcher, watch all file types"
```

---

## Chunk 4: README update

### Task 4: Document resources in README

**Files:**
- Modify: `README.md`

- [ ] **Step 1: Add Resources section to README**

After the existing "Prompt Files" section, add:

```markdown
## Resource Files

Place any file in `~/.config/promptd/resources/` to expose it as an MCP resource:

- **Static files** (`.md`, `.json`, `.yaml`, etc.) — served as-is
- **Shell scripts** (`.sh`) — executed on demand; stdout is returned as the resource content

```sh
# Example: dynamic resource
cat ~/.config/promptd/resources/git-status.sh
#!/bin/sh
git -C "$PWD" status

# Example: static resource
cat ~/.config/promptd/resources/coding-guidelines.md
# My Coding Guidelines
...
```

Resources are available to agents via `resource://promptd/<filename>`.
```

- [ ] **Step 2: Commit**

```bash
git add README.md
git commit -m "docs: document MCP Resources in README"
```
