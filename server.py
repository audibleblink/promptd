"""blink-mcp: MCP prompt server for syncing slash commands across coding agents."""

import argparse
import logging
import os
from pathlib import Path

from mcp.server.fastmcp import FastMCP
from mcp.types import GetPromptResult

from prompt_loader import load_all_prompts

logger = logging.getLogger(__name__)

DEFAULT_PROMPTS_DIR = Path.home() / ".config" / "blink-mcp" / "prompts"


def create_server(prompts_dir: Path | None = None) -> FastMCP:
    """Create and configure the MCP server with prompts from disk."""
    if prompts_dir is None:
        prompts_dir = Path(
            os.environ.get("BLINK_MCP_PROMPTS_DIR", str(DEFAULT_PROMPTS_DIR))
        )
    prompts_dir = Path(prompts_dir)

    mcp = FastMCP("blink-mcp")

    prompts = load_all_prompts(prompts_dir)
    for prompt_data in prompts:
        _register_prompt(mcp, prompt_data)

    return mcp


def _make_prompt_with_args(body: str):
    """Return a prompt function that substitutes $ARGUMENTS."""

    def prompt_fn(arguments: str) -> str:
        return body.replace("$ARGUMENTS", arguments)

    return prompt_fn


def _make_prompt_no_args(body: str):
    """Return a prompt function that returns body as-is."""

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
        fn = _make_prompt_with_args(body)
    else:
        fn = _make_prompt_no_args(body)

    mcp.prompt(name=name, description=description)(fn)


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


if __name__ == "__main__":
    main()
