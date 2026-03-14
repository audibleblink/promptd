"""blink-mcp: MCP prompt server for syncing slash commands across coding agents."""

import argparse
import asyncio
import logging
import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from mcp.server.fastmcp import FastMCP

from prompt_loader import load_all_prompts
from watcher import PromptWatcher

logger = logging.getLogger(__name__)

DEFAULT_PROMPTS_DIR = Path.home() / ".config" / "blink-mcp" / "prompts"


def create_server(prompts_dir: Path | None = None) -> FastMCP:
    """Create and configure the MCP server with prompts from disk."""
    if prompts_dir is None:
        prompts_dir = Path(
            os.environ.get("BLINK_MCP_PROMPTS_DIR", str(DEFAULT_PROMPTS_DIR))
        )
    prompts_dir = Path(prompts_dir)

    @asynccontextmanager
    async def app_lifespan(server: FastMCP) -> AsyncIterator[None]:
        """Start the filesystem watcher on server startup."""

        async def on_change() -> None:
            """Reload all prompts and notify clients."""
            logger.info("Reloading prompts from %s", prompts_dir)
            new_prompts = load_all_prompts(prompts_dir)
            # PromptManager has no public clear/remove API; clear private dict directly.
            # If FastMCP adds a public API, migrate to it.
            server._prompt_manager._prompts.clear()
            for prompt_data in new_prompts:
                _register_prompt(server, prompt_data)
            try:
                ctx = server.get_context()
                await ctx.session.send_prompt_list_changed()
            except LookupError:
                logger.debug("No active session to notify")

        watcher = PromptWatcher(prompts_dir, on_change=on_change)
        task = asyncio.create_task(watcher.start())
        try:
            yield None
        finally:
            watcher.stop()
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass

    mcp = FastMCP("blink-mcp", lifespan=app_lifespan)

    prompts = load_all_prompts(prompts_dir)
    for prompt_data in prompts:
        _register_prompt(mcp, prompt_data)

    return mcp


def _make_prompt_with_args(body: str):
    """Create a prompt function that accepts an arguments parameter."""

    def prompt_fn(arguments: str) -> str:
        return body.replace("$ARGUMENTS", arguments)

    return prompt_fn


def _make_prompt_no_args(body: str):
    """Create a prompt function with no parameters."""

    def prompt_fn() -> str:
        return body

    return prompt_fn


def _register_prompt(mcp: FastMCP, prompt_data: dict) -> None:
    """Register a single prompt with the FastMCP server."""
    name = prompt_data["name"]
    description = prompt_data["description"]
    body = prompt_data["body"]
    has_arguments = prompt_data["has_arguments"]

    if has_arguments:
        mcp.prompt(name=name, description=description)(_make_prompt_with_args(body))
    else:
        mcp.prompt(name=name, description=description)(_make_prompt_no_args(body))


def main():
    """Entry point: parse args and run the server."""
    parser = argparse.ArgumentParser(description="blink-mcp prompt server")
    parser.add_argument(
        "--prompts-dir",
        type=Path,
        default=None,
        help="Path to prompts directory (default: ~/.config/blink-mcp/prompts/)",
    )
    args = parser.parse_args()

    server = create_server(args.prompts_dir)
    server.run(transport="stdio")


# Module-level server instance for `mcp dev server.py` and direct imports
mcp = create_server()


if __name__ == "__main__":
    main()
