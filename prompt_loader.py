"""Load and parse prompt files from a directory."""

import logging
from pathlib import Path

import frontmatter

logger = logging.getLogger(__name__)


def load_prompt(filepath: Path) -> dict | None:
    """Load a single prompt file.

    Returns a dict with keys: name, description, body, has_arguments.
    Returns None if the file is malformed or missing required fields.
    """
    try:
        post = frontmatter.load(str(filepath))
    except Exception:
        logger.warning("Skipping malformed file: %s", filepath)
        return None

    description = post.metadata.get("description")
    if not description:
        logger.warning("Skipping file without description: %s", filepath)
        return None

    body = post.content
    if body and not body.endswith("\n"):
        body += "\n"
    has_arguments = "$ARGUMENTS" in body

    return {
        "name": filepath.stem,
        "description": description,
        "body": body,
        "has_arguments": has_arguments,
    }


def load_all_prompts(directory: Path) -> list[dict]:
    """Load all valid prompt files from a directory.

    Creates the directory if it doesn't exist.
    Returns a list of prompt dicts.
    """
    directory = Path(directory)
    if not directory.exists():
        logger.info("Creating prompts directory: %s", directory)
        directory.mkdir(parents=True, exist_ok=True)
        return []

    prompts = []
    for filepath in sorted(directory.glob("*.md")):
        prompt = load_prompt(filepath)
        if prompt is not None:
            prompts.append(prompt)

    return prompts
