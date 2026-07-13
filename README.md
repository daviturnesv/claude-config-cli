# claude-config-cli

CLI tool for configuring and monitoring Claude Code.

## Features

- **Profile Management**: Create and manage multiple configuration profiles
- **Templates**: Pre-defined templates for common use cases (coding, creative, analysis)
- **Validation**: Schema validation for configuration files
- **Settings**: Get/set nested configuration values
- **Cross-platform**: Works on Linux, macOS, and Windows

## Installation

```bash
pip install claude-config-cli
```

Or install from source:

```bash
git clone https://github.com/daviturnesv/claude-config-cli.git
cd claude-config-cli
pip install -e .
```

## Quick Start

```bash
# Initialize configuration
claude-config init

# List profiles
claude-config profile

# Create a new profile
claude-config profile coding --model claude-3-5-sonnet --temperature 0.1

# List templates
claude-config template

# Apply a template to a profile
claude-config apply coding --profile default

# Validate configuration
claude-config validate --profile default

# Show current configuration
claude-config show

# Get/set settings
claude-config setting auto_approve
claude-config setting auto_approve true
```

## Commands

### `init`
Initialize default configuration file.

```bash
claude-config init [--force]
```

### `profile`
Manage profiles.

```bash
# List all profiles
claude-config profile

# Create/update a profile
claude-config profile <name> [--model MODEL] [--temperature TEMP] [--max-tokens TOKENS]
```

### `template`
Manage templates.

```bash
# List all templates
claude-config template

# Show template details
claude-config template <name>
```

### `apply`
Apply a template to a profile.

```bash
claude-config apply <template> --profile <profile> [--dry-run]
```

### `validate`
Validate configuration against schema.

```bash
claude-config validate [--profile PROFILE]
```

### `show`
Show current configuration.

```bash
claude-config show
```

### `setting`
Get or set configuration settings.

```bash
# Get setting
claude-config setting <key>

# Set setting (supports JSON)
claude-config setting <key> <value>
claude-config setting complex '{"key": "value"}'
```

## Configuration

Configuration is stored at `~/.config/claude-code/config.yaml`.

Example configuration:

```yaml
version: "1.0"
profiles:
  default:
    model: "claude-3-5-sonnet"
    temperature: 0.2
    max_tokens: 8192
  coding:
    model: "claude-3-5-sonnet"
    temperature: 0.1
    max_tokens: 8192
settings:
  auto_approve: false
  log_level: "info"
templates:
  coding:
    name: "coding"
    description: "Optimized for coding tasks"
    config:
      model: "claude-3-5-sonnet"
      temperature: 0.1
      max_tokens: 8192
  creative:
    name: "creative"
    description: "Optimized for creative writing"
    config:
      model: "claude-3-5-sonnet"
      temperature: 0.8
      max_tokens: 8192
  analysis:
    name: "analysis"
    description: "Optimized for analysis and reasoning"
    config:
      model: "claude-3-5-sonnet"
      temperature: 0.3
      max_tokens: 8192
```

## Development

### Setup

```bash
git clone https://github.com/daviturnesv/claude-config-cli.git
cd claude-config-cli
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

### Running Tests

```bash
pytest
```

With coverage:

```bash
pytest --cov=claude_config_cli
```

### Linting

```bash
ruff check .
ruff format .
```

### Type Checking

```bash
mypy src/claude_config_cli
```

## License

MIT License - see [LICENSE](LICENSE) for details.

## Author

Davi Turnes - [@daviturnesv](https://github.com/daviturnesv)