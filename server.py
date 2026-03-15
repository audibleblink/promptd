"""promptd: MCP prompt server for syncing slash commands across coding agents."""

import argparse
import asyncio
import logging
import os
import subprocess
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from mcp.server.fastmcp import FastMCP

from prompt_loader import load_all_prompts
from resource_loader import load_all_resources
from watcher import FileWatcher

logger = logging.getLogger(__name__)

DEFAULT_PROMPTS_DIR = Path.home() / ".config" / "promptd" / "prompts"
DEFAULT_RESOURCES_DIR = Path.home() / ".config" / "promptd" / "resources"


def create_server(
    prompts_dir: Path | None = None,
    resources_dir: Path | None = None,
) -> FastMCP:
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

    @asynccontextmanager
    async def app_lifespan(server: FastMCP) -> AsyncIterator[None]:
        """Start filesystem watchers on server startup."""

        async def on_prompt_change() -> None:
            """Reload all prompts and notify clients."""
            logger.info("Reloading prompts from %s", prompts_dir)
            new_prompts = load_all_prompts(prompts_dir)
            # PromptManager has no public clear/remove API; clear private dict directly.
            server._prompt_manager._prompts.clear()
            for prompt_data in new_prompts:
                _register_prompt(server, prompt_data)
            try:
                ctx = server.get_context()
                await ctx.session.send_prompt_list_changed()
            except LookupError:
                logger.debug("No active session to notify")

        async def on_resource_change() -> None:
            """Reload all resources and notify clients."""
            logger.info("Reloading resources from %s", resources_dir)
            new_resources = load_all_resources(resources_dir)
            # ResourceManager has no public clear/remove API; clear private dict directly.
            server._resource_manager._resources.clear()
            for resource_data in new_resources:
                _register_resource(server, resource_data)
            try:
                ctx = server.get_context()
                await ctx.session.send_resource_list_changed()
            except LookupError:
                logger.debug("No active session to notify")

        prompt_watcher = FileWatcher(prompts_dir, on_change=on_prompt_change)
        resource_watcher = FileWatcher(resources_dir, on_change=on_resource_change)
        prompt_task = asyncio.create_task(prompt_watcher.start())
        resource_task = asyncio.create_task(resource_watcher.start())
        try:
            yield None
        finally:
            prompt_watcher.stop()
            resource_watcher.stop()
            prompt_task.cancel()
            resource_task.cancel()
            for task in (prompt_task, resource_task):
                try:
                    await task
                except asyncio.CancelledError:
                    pass

    mcp = FastMCP("promptd", lifespan=app_lifespan)

    prompts = load_all_prompts(prompts_dir)
    for prompt_data in prompts:
        _register_prompt(mcp, prompt_data)

    resources = load_all_resources(resources_dir)
    for resource_data in resources:
        _register_resource(mcp, resource_data)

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


def _make_script_handler(
    mcp: FastMCP, uri: str, name: str, mime_type: str, filepath: Path
):
    """Register a script resource handler."""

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
                logger.warning(
                    "Script %s exited with code %d", filepath, result.returncode
                )
                return result.stderr or f"Script exited with code {result.returncode}"
            return result.stdout
        except subprocess.TimeoutExpired:
            logger.warning("Script %s timed out", filepath)
            return "Script timed out after 5 seconds"


def _make_static_handler(
    mcp: FastMCP, uri: str, name: str, mime_type: str, filepath: Path
):
    """Register a static file resource handler."""

    @mcp.resource(uri, name=name, mime_type=mime_type)
    def static_handler() -> str:
        return filepath.read_text()


def _register_resource(mcp: FastMCP, resource_data: dict) -> None:
    """Register a single resource with the FastMCP server."""
    uri = resource_data["uri"]
    name = resource_data["name"]
    mime_type = resource_data["mime_type"]
    is_script = resource_data["is_script"]
    filepath = resource_data["filepath"]

    if is_script:
        _make_script_handler(mcp, uri, name, mime_type, filepath)
    else:
        _make_static_handler(mcp, uri, name, mime_type, filepath)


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


# Module-level server instance for `mcp dev server.py` and direct imports
mcp = create_server()


if __name__ == "__main__":
    main()
