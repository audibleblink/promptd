"""Load and register resource files from a directory."""

import logging
import mimetypes
from pathlib import Path

logger = logging.getLogger(__name__)

# Register MIME types that Python's mimetypes module may not know on all platforms.
mimetypes.add_type("text/plain", ".sh")
mimetypes.add_type("text/plain", ".md")
mimetypes.add_type("text/yaml", ".yaml")
mimetypes.add_type("text/yaml", ".yml")


def load_resource(filepath: Path) -> dict | None:
    """Load a single resource file.

    Returns a dict with keys: name, uri, mime_type, is_script, filepath.
    Returns None if the file cannot be read.
    """
    try:
        filepath = Path(filepath)
        filepath.stat()  # raises OSError if file is missing or unreadable
        name = filepath.name
        uri = f"resource://promptd/{name}"
        mime_type, _ = mimetypes.guess_type(filepath.name)
        if mime_type is None:
            mime_type = "text/plain"
        is_script = (
            filepath.suffix == ".sh"
        )  # only .sh files are treated as executable scripts

        return {
            "name": name,
            "uri": uri,
            "mime_type": mime_type,
            "is_script": is_script,
            "filepath": filepath,
        }
    except OSError:
        logger.warning("Skipping unreadable resource file: %s", filepath)
        return None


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
        if filepath.is_file() and not filepath.name.startswith("."):
            resource = load_resource(filepath)
            if resource is not None:
                resources.append(resource)

    return resources
