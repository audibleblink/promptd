"""Tests for resource_loader module."""

import pytest
from resource_loader import load_resource, load_all_resources


class TestLoadResource:
    def test_loads_static_file(self, tmp_path):
        """A .md file is returned as a static resource."""
        f = tmp_path / "guidelines.md"
        f.write_text("# My Guidelines\n")
        result = load_resource(f)
        assert result["name"] == "guidelines.md"
        assert result["uri"] == "resource://promptd/guidelines.md"
        assert result["mime_type"] == "text/plain"
        assert result["is_script"] is False
        assert result["filepath"] == f

    def test_loads_json_file(self, tmp_path):
        """A .json file gets application/json MIME type."""
        f = tmp_path / "schema.json"
        f.write_text('{"key": "value"}\n')
        result = load_resource(f)
        assert result["mime_type"] == "application/json"
        assert result["is_script"] is False

    def test_loads_script_file(self, tmp_path):
        """A .sh file is marked as a script."""
        f = tmp_path / "git-status.sh"
        f.write_text("#!/bin/sh\ngit status\n")
        result = load_resource(f)
        assert result["name"] == "git-status.sh"
        assert result["uri"] == "resource://promptd/git-status.sh"
        assert result["mime_type"] == "text/plain"
        assert result["is_script"] is True

    def test_unknown_extension_defaults_to_text_plain(self, tmp_path):
        """Files with unknown extensions get text/plain."""
        f = tmp_path / "notes.promptdunknown"
        f.write_text("some notes\n")
        result = load_resource(f)
        assert result["mime_type"] == "text/plain"

    def test_returns_none_for_missing_file(self, tmp_path):
        """Missing file raises OSError which is caught, returning None."""
        f = tmp_path / "ghost.md"
        result = load_resource(f)
        assert result is None


class TestLoadAllResources:
    def test_loads_multiple_files(self, tmp_path):
        """Loads all files from a directory."""
        (tmp_path / "a.md").write_text("# A\n")
        (tmp_path / "b.sh").write_text("#!/bin/sh\necho hi\n")
        results = load_all_resources(tmp_path)
        assert len(results) == 2
        names = {r["name"] for r in results}
        assert names == {"a.md", "b.sh"}

    def test_empty_directory(self, tmp_path):
        """Empty directory returns empty list."""
        results = load_all_resources(tmp_path)
        assert results == []

    def test_creates_directory_if_missing(self, tmp_path):
        """Missing directory is created and empty list returned."""
        missing = tmp_path / "resources"
        results = load_all_resources(missing)
        assert results == []
        assert missing.exists()
