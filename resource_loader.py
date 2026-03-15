"""Load and register resource files from a directory."""

import logging
import mimetypes
from pathlib import Path

logger = logging.getLogger(__name__)

# Ensure these extensions map to text/plain (system mimetypes may differ)
mimetypes.add_type("text/plain", ".sh")
mimetypes.add_type("text/plain", ".md")
mimetypes.add_type("text/yaml", ".yaml")
mimetypes.add_type("text/yaml", ".yml")


def load_resource(filepath: Path) -> dict | None:
    """Load a single resource file.

    Returns a dict with keys: name, uri, mime_type, is_script, filepath.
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
        "filepath": filepath,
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
