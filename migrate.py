"""One-time migration script: copy opencode commands to blink-mcp prompts.

Strips agent-specific frontmatter fields (agent, subtask) and keeps only
the description field and body content.

Usage:
    python migrate.py [--source ~/.config/opencode/command] [--dest ~/.config/blink-mcp/prompts]
"""

import argparse
import logging
from pathlib import Path

import frontmatter

logger = logging.getLogger(__name__)

STRIP_FIELDS = {"agent", "subtask"}

DEFAULT_SOURCE = Path.home() / ".config" / "opencode" / "command"
DEFAULT_DEST = Path.home() / ".config" / "blink-mcp" / "prompts"


def migrate_opencode_commands(source: Path, dest: Path) -> None:
    """Migrate all .md files from source to dest, stripping agent-specific fields."""
    dest.mkdir(parents=True, exist_ok=True)

    for filepath in sorted(source.glob("*.md")):
        try:
            post = frontmatter.load(str(filepath))
        except Exception:
            logger.warning("Skipping malformed file: %s", filepath)
            continue

        # Strip agent-specific fields
        for field in STRIP_FIELDS:
            post.metadata.pop(field, None)

        # Write cleaned file
        out_path = dest / filepath.name
        out_path.write_text(frontmatter.dumps(post))
        logger.info("Migrated: %s -> %s", filepath.name, out_path)


def main():
    logging.basicConfig(level=logging.INFO)
    parser = argparse.ArgumentParser(
        description="Migrate opencode commands to blink-mcp prompts"
    )
    parser.add_argument(
        "--source", type=Path, default=DEFAULT_SOURCE, help="Source command directory"
    )
    parser.add_argument(
        "--dest", type=Path, default=DEFAULT_DEST, help="Destination prompts directory"
    )
    args = parser.parse_args()

    if not args.source.exists():
        logger.error("Source directory does not exist: %s", args.source)
        return

    migrate_opencode_commands(args.source, args.dest)
    logger.info(
        "Migration complete. %d files migrated.", len(list(args.dest.glob("*.md")))
    )


if __name__ == "__main__":
    main()
