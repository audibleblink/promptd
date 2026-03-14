"""Tests for filesystem watcher."""

import asyncio
import pytest
from pathlib import Path
from unittest.mock import AsyncMock

from watcher import PromptWatcher


@pytest.fixture(params=["asyncio"])
def anyio_backend(request):
    """Run watcher tests only under asyncio — the watcher uses asyncio primitives."""
    return request.param


@pytest.fixture
def prompts_dir(tmp_path):
    (tmp_path / "initial.md").write_text("---\ndescription: Initial\n---\n\nBody\n")
    return tmp_path


@pytest.mark.anyio
async def test_watcher_detects_new_file(prompts_dir):
    """Watcher calls the reload callback when a new file is added."""
    callback = AsyncMock()
    watcher = PromptWatcher(prompts_dir, on_change=callback)

    task = asyncio.create_task(watcher.start())
    try:
        # Give watcher time to initialize
        await asyncio.sleep(0.5)

        # Create a new file
        (prompts_dir / "new.md").write_text("---\ndescription: New\n---\n\nNew body\n")

        # Wait for detection
        await asyncio.sleep(2.0)

        assert callback.call_count >= 1
    finally:
        watcher.stop()
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass
