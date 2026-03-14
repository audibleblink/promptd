"""Filesystem watcher for prompt directory changes."""

import asyncio
import logging
from collections.abc import Callable, Coroutine
from pathlib import Path
from typing import Any

from watchfiles import awatch

logger = logging.getLogger(__name__)


class PromptWatcher:
    """Watches a directory for .md file changes and triggers a callback."""

    def __init__(
        self,
        directory: Path,
        on_change: Callable[[], Coroutine[Any, Any, None]],
    ):
        self.directory = directory
        self.on_change = on_change
        self._stop_event = asyncio.Event()

    async def start(self) -> None:
        """Start watching for file changes."""
        logger.info("Watching for changes in: %s", self.directory)
        async for changes in awatch(self.directory, stop_event=self._stop_event):
            # Filter to only .md file changes
            md_changes = [
                (change_type, path)
                for change_type, path in changes
                if path.endswith(".md")
            ]
            if md_changes:
                logger.info("Detected prompt changes: %s", md_changes)
                await self.on_change()

    def stop(self) -> None:
        """Signal the watcher to stop."""
        self._stop_event.set()
