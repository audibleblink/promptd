"""Tests for the migration script."""

import pytest
from pathlib import Path
from migrate import migrate_opencode_commands


@pytest.fixture
def source_dir(tmp_path):
    """Simulate opencode command directory."""
    src = tmp_path / "source"
    src.mkdir()
    (src / "commit.md").write_text(
        "---\n"
        "description: Create well-formatted commits\n"
        "agent: git\n"
        "subtask: true\n"
        "---\n"
        "\n"
        "Commit message for: $ARGUMENTS\n"
    )
    (src / "sdd-new.md").write_text(
        "---\n"
        "description: Start a new change\n"
        "agent: build\n"
        "---\n"
        "\n"
        "Create a PRD for: $ARGUMENTS\n"
    )
    return src


@pytest.fixture
def dest_dir(tmp_path):
    return tmp_path / "dest"


def test_migrates_files(source_dir, dest_dir):
    """Files are copied with agent-specific frontmatter stripped."""
    migrate_opencode_commands(source_dir, dest_dir)

    commit = (dest_dir / "commit.md").read_text()
    assert "description: Create well-formatted commits" in commit
    assert "agent:" not in commit
    assert "subtask:" not in commit
    assert "$ARGUMENTS" in commit


def test_preserves_body(source_dir, dest_dir):
    """Body content is preserved exactly."""
    migrate_opencode_commands(source_dir, dest_dir)

    sdd = (dest_dir / "sdd-new.md").read_text()
    assert "Create a PRD for: $ARGUMENTS" in sdd


def test_creates_dest_directory(source_dir, dest_dir):
    """Destination directory is created if it doesn't exist."""
    assert not dest_dir.exists()
    migrate_opencode_commands(source_dir, dest_dir)
    assert dest_dir.exists()


def test_migrates_all_md_files(source_dir, dest_dir):
    """All .md files are migrated."""
    migrate_opencode_commands(source_dir, dest_dir)
    migrated = list(dest_dir.glob("*.md"))
    assert len(migrated) == 2
