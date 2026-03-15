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

## Usage

### Run directly

```sh
uvx --from git+https://github.com/audibleblink/promptd promptd
```

### With a custom prompts directory

```sh
uvx --from git+https://github.com/audibleblink/promptd promptd --prompts-dir ~/my/prompts
# or
PROMPTD_PROMPTS_DIR=~/my/prompts uvx --from git+https://github.com/audibleblink/promptd promptd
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
