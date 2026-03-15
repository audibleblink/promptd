# promptd

Tool-less MCP server focused on serving the other 2 primitives --- prompts and resources

## Prompt Files

Place `.md` files in `~/.config/promptd/prompts/`:

```markdown
---
description: Short description shown to agents
---

Do something useful with $ARGUMENTS
```

- Filename stem becomes the prompt name (`commit.md` → `/commit`)
- `$ARGUMENTS` in the body adds a required argument field

## Resource Files

Place any file in `~/.config/promptd/resources/` to expose it as an MCP resource:

- **Static files** (`.md`, `.json`, `.yaml`, etc.) — served as-is
- **Shell scripts** (`.sh`) — executed on demand; stdout is returned as the resource content

```sh
# Dynamic resource: runs on every read
cat ~/.config/promptd/resources/git-status.sh
#!/bin/sh
git -C "$PWD" status

# Static resource: content served directly
cat ~/.config/promptd/resources/coding-guidelines.md
# My Coding Guidelines
...
```

Resources are available to agents via `resource://promptd/<filename>`.

## Usage

### Run directly

```sh
uvx --from git+https://github.com/audibleblink/promptd promptd
```

### With custom directories

```sh
uvx --from git+https://github.com/audibleblink/promptd promptd --prompts-dir ~/my/prompts --resources-dir ~/my/resources
# or
PROMPTD_PROMPTS_DIR=~/my/prompts PROMPTD_RESOURCES_DIR=~/my/resources uvx --from git+https://github.com/audibleblink/promptd promptd
```

### opencode

```jsonc
// opencode.jsonc
{
  "mcp": {
    "qq": {
      "type": "local",
      "command": ["uvx", "--from", "git+https://github.com/audibleblink/promptd", "promptd"],
      "enabled": true
    }
  }
}
```

### Claude Code / other agents

Add to your MCP config with the same `uvx` command above.

## Development

```sh
uv run pytest        # run tests
uv run server.py     # run locally
```
