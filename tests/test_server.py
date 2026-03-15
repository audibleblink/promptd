"""Tests for the MCP server prompt registration."""

import pytest
from pathlib import Path
from mcp.types import GetPromptResult


@pytest.fixture
def prompts_dir(tmp_path):
    """Create a temp directory with test prompt files."""
    (tmp_path / "greet.md").write_text(
        "---\ndescription: Greet the user\n---\n\nHello there!\n"
    )
    (tmp_path / "commit.md").write_text(
        "---\ndescription: Create a commit\n---\n\nWrite a commit for: $ARGUMENTS\n"
    )
    return tmp_path


@pytest.fixture
def server(prompts_dir):
    """Create a server instance pointing at test prompts."""
    from server import create_server

    return create_server(prompts_dir)


@pytest.mark.anyio
async def test_list_prompts(server):
    """Server lists all loaded prompts."""
    prompts = await server.list_prompts()
    names = {p.name for p in prompts}
    assert "greet" in names
    assert "commit" in names


@pytest.mark.anyio
async def test_get_prompt_without_arguments(server):
    """Getting a prompt without $ARGUMENTS returns the body as-is."""
    result = await server.get_prompt("greet")
    assert isinstance(result, GetPromptResult)
    assert len(result.messages) == 1
    msg = result.messages[0]
    assert msg.role == "user"
    assert msg.content.text == "Hello there!\n"


@pytest.mark.anyio
async def test_get_prompt_with_arguments(server):
    """Getting a prompt with $ARGUMENTS substitutes the value."""
    result = await server.get_prompt("commit", arguments={"arguments": "fix typo"})
    assert isinstance(result, GetPromptResult)
    msg = result.messages[0]
    assert "fix typo" in msg.content.text
    assert "$ARGUMENTS" not in msg.content.text


@pytest.mark.anyio
async def test_get_prompt_with_arguments_missing(server):
    """Getting a prompt that expects arguments without providing them raises an error."""
    with pytest.raises(Exception):
        await server.get_prompt("commit", arguments={})


@pytest.mark.anyio
async def test_get_nonexistent_prompt(server):
    """Getting a prompt that doesn't exist raises an error."""
    with pytest.raises(Exception):
        await server.get_prompt("nonexistent")


@pytest.fixture
def resources_dir(tmp_path):
    """Create a temp directory with test resource files."""
    resources = tmp_path / "resources"
    resources.mkdir()
    (resources / "notes.md").write_text("# Architecture Notes\n")
    script = resources / "info.sh"
    script.write_text("#!/bin/sh\necho 'hello from script'\n")
    script.chmod(0o755)
    return resources


@pytest.fixture
def server_with_resources(prompts_dir, resources_dir):
    """Server with both prompts and resources dirs."""
    from server import create_server

    return create_server(prompts_dir=prompts_dir, resources_dir=resources_dir)


@pytest.mark.anyio
async def test_list_resources(server_with_resources):
    """Server lists all loaded resources."""
    resources = await server_with_resources.list_resources()
    uris = {str(r.uri) for r in resources}
    assert "resource://promptd/notes.md" in uris
    assert "resource://promptd/info.sh" in uris


@pytest.mark.anyio
async def test_read_static_resource(server_with_resources):
    """Reading a static resource returns file content."""
    result = await server_with_resources.read_resource("resource://promptd/notes.md")
    assert "Architecture Notes" in str(result)


@pytest.mark.anyio
async def test_read_script_resource(server_with_resources):
    """Reading a script resource returns its stdout."""
    result = await server_with_resources.read_resource("resource://promptd/info.sh")
    assert "hello from script" in str(result)


@pytest.mark.anyio
async def test_read_nonexistent_resource(server_with_resources):
    """Reading a resource that doesn't exist raises an error."""
    with pytest.raises(Exception):
        await server_with_resources.read_resource("resource://promptd/nonexistent.md")
