"""Tests for prompt_loader module."""

import pytest
from prompt_loader import load_prompt, load_all_prompts


class TestLoadPrompt:
    def test_loads_basic_prompt(self, tmp_path):
        """A prompt with description and no arguments."""
        prompt_file = tmp_path / "greet.md"
        prompt_file.write_text(
            "---\n"
            "description: Greet the user\n"
            "---\n"
            "\n"
            "Hello! How can I help you today?\n"
        )
        result = load_prompt(prompt_file)
        assert result["name"] == "greet"
        assert result["description"] == "Greet the user"
        assert result["body"] == "Hello! How can I help you today?\n"
        assert result["has_arguments"] is False

    def test_loads_prompt_with_arguments(self, tmp_path):
        """A prompt containing $ARGUMENTS gets has_arguments=True."""
        prompt_file = tmp_path / "commit.md"
        prompt_file.write_text(
            "---\ndescription: Create a commit\n---\n\nCommit message for: $ARGUMENTS\n"
        )
        result = load_prompt(prompt_file)
        assert result["name"] == "commit"
        assert result["has_arguments"] is True

    def test_ignores_extra_frontmatter_fields(self, tmp_path):
        """Extra fields like agent and subtask are ignored."""
        prompt_file = tmp_path / "test.md"
        prompt_file.write_text(
            "---\n"
            "description: A test prompt\n"
            "agent: build\n"
            "subtask: true\n"
            "---\n"
            "\n"
            "Test body\n"
        )
        result = load_prompt(prompt_file)
        assert result["description"] == "A test prompt"
        assert "agent" not in result
        assert "subtask" not in result

    def test_skips_file_without_frontmatter(self, tmp_path):
        """Files with unparseable YAML frontmatter return None."""
        prompt_file = tmp_path / "bad.md"
        prompt_file.write_text("---\ninvalid: yaml: :\n---\nBody\n")
        result = load_prompt(prompt_file)
        assert result is None

    def test_normalizes_missing_trailing_newline(self, tmp_path):
        """Body without a trailing newline gets one appended."""
        prompt_file = tmp_path / "nonewline.md"
        prompt_file.write_text(
            "---\ndescription: No trailing newline\n---\n\nBody without newline"
        )
        result = load_prompt(prompt_file)
        assert result["body"] == "Body without newline\n"

    def test_skips_file_without_description(self, tmp_path):
        """Files with frontmatter but no description return None."""
        prompt_file = tmp_path / "nodesc.md"
        prompt_file.write_text("---\nagent: build\n---\n\nBody text\n")
        result = load_prompt(prompt_file)
        assert result is None


class TestLoadAllPrompts:
    def test_loads_multiple_prompts(self, tmp_path):
        """Loads all valid .md files from a directory."""
        (tmp_path / "a.md").write_text("---\ndescription: Prompt A\n---\n\nBody A\n")
        (tmp_path / "b.md").write_text("---\ndescription: Prompt B\n---\n\nBody B\n")
        results = load_all_prompts(tmp_path)
        assert len(results) == 2
        names = {r["name"] for r in results}
        assert names == {"a", "b"}

    def test_skips_non_md_files(self, tmp_path):
        """Non-.md files are ignored."""
        (tmp_path / "readme.txt").write_text("not a prompt")
        (tmp_path / "valid.md").write_text("---\ndescription: Valid\n---\n\nBody\n")
        results = load_all_prompts(tmp_path)
        assert len(results) == 1

    def test_skips_malformed_files(self, tmp_path):
        """Malformed .md files are skipped, valid ones still load."""
        (tmp_path / "bad.md").write_text("no frontmatter here")
        (tmp_path / "good.md").write_text("---\ndescription: Good\n---\n\nBody\n")
        results = load_all_prompts(tmp_path)
        assert len(results) == 1
        assert results[0]["name"] == "good"

    def test_empty_directory(self, tmp_path):
        """Empty directory returns empty list."""
        results = load_all_prompts(tmp_path)
        assert results == []

    def test_creates_directory_if_missing(self, tmp_path):
        """If directory doesn't exist, it's created and empty list returned."""
        missing_dir = tmp_path / "nonexistent"
        results = load_all_prompts(missing_dir)
        assert results == []
        assert missing_dir.exists()
