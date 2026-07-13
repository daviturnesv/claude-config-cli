"""CLI tool for configuring and monitoring Claude Code."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import click
import jsonschema
import yaml
from pydantic import BaseModel, Field
from rich.console import Console
from rich.table import Table
from rich.tree import Tree

console = Console()


class ConfigSchema(BaseModel):
    """Schema for Claude Code configuration."""

    model_config = {
        "extra": "allow",
    }

    version: str = "1.0"
    profiles: dict[str, dict[str, Any]] = Field(default_factory=dict)
    settings: dict[str, Any] = Field(default_factory=dict)
    templates: dict[str, dict[str, Any]] = Field(default_factory=dict)


DEFAULT_SCHEMA = {
    "type": "object",
    "properties": {
        "version": {"type": "string"},
        "profiles": {
            "type": "object",
            "patternProperties": {
                ".*": {
                    "type": "object",
                    "properties": {
                        "model": {"type": "string"},
                        "temperature": {"type": "number", "minimum": 0, "maximum": 2},
                        "max_tokens": {"type": "integer", "minimum": 1},
                    },
                }
            },
        },
        "settings": {
            "type": "object",
            "properties": {
                "auto_approve": {"type": "boolean"},
                "log_level": {"type": "string", "enum": ["debug", "info", "warn", "error"]},
            },
        },
        "templates": {
            "type": "object",
            "patternProperties": {
                ".*": {"type": "object"},
            },
        },
    },
    "required": ["version"],
}


DEFAULT_TEMPLATES = {
    "coding": {
        "name": "coding",
        "description": "Optimized for coding tasks",
        "config": {
            "model": "claude-3-5-sonnet",
            "temperature": 0.1,
            "max_tokens": 8192,
        },
    },
    "creative": {
        "name": "creative",
        "description": "Optimized for creative writing",
        "config": {
            "model": "claude-3-5-sonnet",
            "temperature": 0.8,
            "max_tokens": 8192,
        },
    },
    "analysis": {
        "name": "analysis",
        "description": "Optimized for analysis and reasoning",
        "config": {
            "model": "claude-3-5-sonnet",
            "temperature": 0.3,
            "max_tokens": 8192,
        },
    },
}


def get_config_path() -> Path:
    """Get the path to the config file."""
    return Path.home() / ".config" / "claude-code" / "config.yaml"


def load_config() -> dict[str, Any]:
    """Load configuration from file."""
    config_path = get_config_path()
    if not config_path.exists():
        return {"version": "1.0", "profiles": {}, "settings": {}, "templates": {}}

    with config_path.open() as f:
        return yaml.safe_load(f) or {}


def save_config(config: dict[str, Any]) -> None:
    """Save configuration to file."""
    config_path = get_config_path()
    config_path.parent.mkdir(parents=True, exist_ok=True)
    with config_path.open("w") as f:
        yaml.dump(config, f, default_flow_style=False, sort_keys=False)


def validate_config(config: dict[str, Any]) -> tuple[bool, list[str]]:
    """Validate configuration against schema."""
    errors = []
    try:
        jsonschema.validate(instance=config, schema=DEFAULT_SCHEMA)
    except jsonschema.ValidationError as e:
        errors.append(f"Schema validation error: {e.message}")
    except Exception as e:
        errors.append(f"Validation error: {e}")
    return len(errors) == 0, errors


def parse_value(value: str) -> Any:
    """Parse a value, attempting JSON first."""
    try:
        return json.loads(value)
    except json.JSONDecodeError:
        return value


@click.group()
@click.version_option(version="0.1.0")
def main() -> None:
    """CLI tool for configuring and monitoring Claude Code."""
    pass


@main.command()
@click.option("--force", is_flag=True, help="Overwrite existing config")
def init(force: bool) -> None:
    """Initialize default configuration."""
    config_path = get_config_path()

    if config_path.exists() and not force:
        console.print("[yellow]Config already exists. Use --force to overwrite.[/yellow]")
        return

    config = {
        "version": "1.0",
        "profiles": {
            "default": {
                "model": "claude-3-5-sonnet",
                "temperature": 0.2,
                "max_tokens": 4096,
            }
        },
        "settings": {
            "auto_approve": False,
            "log_level": "info",
        },
        "templates": DEFAULT_TEMPLATES,
    }

    save_config(config)
    console.print(f"[green]Created config at {config_path}[/green]")


@main.command()
@click.argument("profile_name", required=False)
@click.option("--model", help="Model to use")
@click.option("--temperature", type=float, help="Temperature (0-2)")
@click.option("--max-tokens", type=int, help="Max tokens")
def profile(profile_name: str | None, model: str | None, temperature: float | None, max_tokens: int | None) -> None:
    """Manage profiles."""
    config = load_config()

    if profile_name is None:
        # List profiles
        table = Table(title="Profiles")
        table.add_column("Name", style="cyan")
        table.add_column("Model", style="green")
        table.add_column("Temperature", style="yellow")
        table.add_column("Max Tokens", style="magenta")

        for name, profile in config.get("profiles", {}).items():
            table.add_row(
                name,
                profile.get("model", "N/A"),
                str(profile.get("temperature", "N/A")),
                str(profile.get("max_tokens", "N/A")),
            )
        console.print(table)
        return

    # Create or update profile
    if profile_name not in config.get("profiles", {}):
        config["profiles"][profile_name] = {}

    if model:
        config["profiles"][profile_name]["model"] = model
    if temperature is not None:
        if not 0 <= temperature <= 2:
            console.print("[red]Temperature must be between 0 and 2[/red]")
            return
        config["profiles"][profile_name]["temperature"] = temperature
    if max_tokens is not None:
        if max_tokens < 1:
            console.print("[red]Max tokens must be >= 1[/red]")
            return
        config["profiles"][profile_name]["max_tokens"] = max_tokens

    save_config(config)
    console.print(f"[green]Updated profile '{profile_name}'[/green]")


@main.command()
@click.argument("template_name", required=False)
def template(template_name: str | None) -> None:
    """Manage templates."""
    config = load_config()

    templates = config.get("templates", {})
    if not templates:
        templates = DEFAULT_TEMPLATES

    if template_name is None:
        # List templates
        table = Table(title="Templates")
        table.add_column("Name", style="cyan")
        table.add_column("Description", style="green")

        for name, tmpl in templates.items():
            table.add_row(name, tmpl.get("description", "N/A"))
        console.print(table)
        return

    # Show template details
    if template_name not in templates:
        console.print(f"[red]Template '{template_name}' not found[/red]")
        return

    tmpl = templates[template_name]
    tree = Tree(f"[bold cyan]{tmpl.get('name', template_name)}[/bold cyan]")
    tree.add(f"[green]Description:[/green] {tmpl.get('description', 'N/A')}")
    config_tree = tree.add("[green]Config:[/green]")
    for key, value in tmpl.get("config", {}).items():
        config_tree.add(f"{key}: {value}")
    console.print(tree)


@main.command()
@click.argument("template_name")
@click.option("--profile", default="default", help="Profile to apply to")
@click.option("--dry-run", is_flag=True, help="Show what would change without applying")
def apply(template_name: str, profile: str, dry_run: bool) -> None:
    """Apply a template to a profile."""
    config = load_config()

    templates = config.get("templates", {})
    if not templates:
        templates = DEFAULT_TEMPLATES

    if template_name not in templates:
        console.print(f"[red]Template '{template_name}' not found[/red]")
        return

    if profile not in config.get("profiles", {}):
        console.print(f"[red]Profile '{profile}' not found[/red]")
        return

    tmpl = templates[template_name]
    changes = {}

    for key, value in tmpl.get("config", {}).items():
        current = config["profiles"][profile].get(key)
        if current != value:
            changes[key] = {"from": current, "to": value}

    if not changes:
        console.print("[yellow]No changes needed[/yellow]")
        return

    table = Table(title=f"Changes for profile '{profile}'")
    table.add_column("Setting", style="cyan")
    table.add_column("From", style="red")
    table.add_column("To", style="green")

    for key, change in changes.items():
        table.add_row(key, str(change["from"]), str(change["to"]))

    console.print(table)

    if dry_run:
        console.print("[yellow]Dry run - no changes applied[/yellow]")
        return

    for key, change in changes.items():
        config["profiles"][profile][key] = change["to"]

    save_config(config)
    console.print(f"[green]Applied template '{template_name}' to profile '{profile}'[/green]")


@main.command()
@click.option("--profile", help="Profile to validate")
def validate(profile: str | None) -> None:
    """Validate configuration."""
    config = load_config()

    # Validate schema
    valid, errors = validate_config(config)
    if not valid:
        for error in errors:
            console.print(f"[red]{error}[/red]")
        return

    # Validate specific profile if given
    if profile:
        if profile not in config.get("profiles", {}):
            console.print(f"[red]Profile '{profile}' not found[/red]")
            return

        prof = config["profiles"][profile]
        if "model" not in prof:
            console.print(f"[red]Profile '{profile}' missing required field: model[/red]")
            return

        temp = prof.get("temperature", 0.2)
        if not 0 <= temp <= 2:
            console.print(f"[red]Profile '{profile}' temperature out of range: {temp}[/red]")
            return

        max_tokens = prof.get("max_tokens", 4096)
        if max_tokens < 1:
            console.print(f"[red]Profile '{profile}' max_tokens must be >= 1: {max_tokens}[/red]")
            return

    console.print("[green]Configuration is valid[/green]")


@main.command()
def show() -> None:
    """Show current configuration."""
    config = load_config()

    tree = Tree("[bold cyan]Claude Code Configuration[/bold cyan]")

    # Profiles
    profiles_tree = tree.add("[green]Profiles[/green]")
    for name, profile in config.get("profiles", {}).items():
        prof_tree = profiles_tree.add(f"[cyan]{name}[/cyan]")
        for key, value in profile.items():
            prof_tree.add(f"{key}: {value}")

    # Settings
    settings_tree = tree.add("[green]Settings[/green]")
    for key, value in config.get("settings", {}).items():
        settings_tree.add(f"{key}: {value}")

    # Templates
    templates_tree = tree.add("[green]Templates[/green]")
    for name, tmpl in config.get("templates", {}).items():
        tmpl_tree = templates_tree.add(f"[cyan]{name}[/cyan]")
        tmpl_tree.add(f"Description: {tmpl.get('description', 'N/A')}")
        for key, value in tmpl.get("config", {}).items():
            tmpl_tree.add(f"{key}: {value}")

    console.print(tree)


@main.command()
@click.argument("key")
@click.argument("value", required=False)
def setting(key: str, value: str | None) -> None:
    """Get or set a setting."""
    config = load_config()

    if value is None:
        # Get setting
        keys = key.split(".")
        current = config
        for k in keys:
            if isinstance(current, dict) and k in current:
                current = current[k]
            else:
                console.print(f"[red]Setting '{key}' not found[/red]")
                return
        console.print(f"{key}: {current}")
        return

    # Set setting
    keys = key.split(".")
    current = config
    for k in keys[:-1]:
        if k not in current:
            current[k] = {}
        current = current[k]

    current[keys[-1]] = parse_value(value)
    save_config(config)
    console.print(f"[green]Set '{key}' = {current[keys[-1]]}[/green]")


if __name__ == "__main__":
    main()
