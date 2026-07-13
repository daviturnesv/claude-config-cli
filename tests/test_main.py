"""Tests for claude-config-cli."""

from pathlib import Path
from unittest.mock import patch

import pytest
import yaml
from click.testing import CliRunner

from claude_config_cli.main import (
    DEFAULT_TEMPLATES,
    ConfigSchema,
    load_config,
    main,
    save_config,
    validate_config,
)


@pytest.fixture
def runner() -> CliRunner:
    """Create a CLI runner."""
    return CliRunner()


@pytest.fixture
def temp_config_dir(tmp_path: Path) -> Path:
    """Create a temporary config directory."""
    config_dir = tmp_path / ".config" / "claude-code"
    config_dir.mkdir(parents=True)
    return config_dir


def test_load_config_empty(temp_config_dir: Path) -> None:
    """Test loading config when file doesn't exist."""
    with patch("claude_config_cli.main.get_config_path", return_value=temp_config_dir / "config.yaml"):
        config = load_config()
        assert config == {"version": "1.0", "profiles": {}, "settings": {}, "templates": {}}


def test_load_config_existing(temp_config_dir: Path) -> None:
    """Test loading existing config."""
    config_file = temp_config_dir / "config.yaml"
    test_config = {"version": "1.0", "profiles": {"default": {"model": "test"}}}
    with config_file.open("w") as f:
        yaml.dump(test_config, f)

    with patch("claude_config_cli.main.get_config_path", return_value=config_file):
        config = load_config()
        assert config["profiles"]["default"]["model"] == "test"


def test_save_config(temp_config_dir: Path) -> None:
    """Test saving config."""
    config_file = temp_config_dir / "config.yaml"
    test_config = {"version": "1.0", "profiles": {"test": {"model": "claude"}}}

    with patch("claude_config_cli.main.get_config_path", return_value=config_file):
        save_config(test_config)
        assert config_file.exists()
        loaded = yaml.safe_load(config_file.read_text())
        assert loaded["profiles"]["test"]["model"] == "claude"


def test_validate_config_valid() -> None:
    """Test validation of valid config."""
    config = {
        "version": "1.0",
        "profiles": {"default": {"model": "claude-3-5-sonnet", "temperature": 0.5}},
        "settings": {"auto_approve": False},
    }
    valid, errors = validate_config(config)
    assert valid
    assert errors == []


def test_validate_config_invalid_schema() -> None:
    """Test validation fails for invalid schema."""
    config = {"version": "1.0", "profiles": "not_an_object"}
    valid, errors = validate_config(config)
    assert not valid
    assert len(errors) > 0


def test_config_schema_model() -> None:
    """Test ConfigSchema pydantic model."""
    config = ConfigSchema(
        version="1.0",
        profiles={"default": {"model": "claude"}},
        settings={"auto_approve": True},
    )
    assert config.version == "1.0"
    assert config.profiles["default"]["model"] == "claude"


def test_init_command(runner: CliRunner, temp_config_dir: Path) -> None:
    """Test init command."""
    config_file = temp_config_dir / "config.yaml"

    with patch("claude_config_cli.main.get_config_path", return_value=config_file):
        result = runner.invoke(main, ["init"])
        assert result.exit_code == 0
        assert "Created config" in result.output
        assert config_file.exists()


def test_init_command_force(runner: CliRunner, temp_config_dir: Path) -> None:
    """Test init command with --force."""
    config_file = temp_config_dir / "config.yaml"
    config_file.write_text("version: '1.0'\nprofiles: {}\n")

    with patch("claude_config_cli.main.get_config_path", return_value=config_file):
        result = runner.invoke(main, ["init", "--force"])
        assert result.exit_code == 0
        assert "Created config" in result.output


def test_init_command_exists_no_force(runner: CliRunner, temp_config_dir: Path) -> None:
    """Test init command when config exists without --force."""
    config_file = temp_config_dir / "config.yaml"
    config_file.write_text("version: '1.0'\nprofiles: {}\n")

    with patch("claude_config_cli.main.get_config_path", return_value=config_file):
        result = runner.invoke(main, ["init"])
        assert result.exit_code == 0
        assert "already exists" in result.output


def test_profile_list(runner: CliRunner, temp_config_dir: Path) -> None:
    """Test listing profiles."""
    config_file = temp_config_dir / "config.yaml"
    test_config = {
        "version": "1.0",
        "profiles": {
            "default": {"model": "claude-3-5-sonnet", "temperature": 0.2},
            "coding": {"model": "claude-3-5-sonnet", "temperature": 0.1},
        },
    }
    with config_file.open("w") as f:
        yaml.dump(test_config, f)

    with patch("claude_config_cli.main.get_config_path", return_value=config_file):
        result = runner.invoke(main, ["profile"])
        assert result.exit_code == 0
        assert "default" in result.output
        assert "coding" in result.output


def test_profile_create(runner: CliRunner, temp_config_dir: Path) -> None:
    """Test creating a profile."""
    config_file = temp_config_dir / "config.yaml"
    test_config = {"version": "1.0", "profiles": {}}
    with config_file.open("w") as f:
        yaml.dump(test_config, f)

    with patch("claude_config_cli.main.get_config_path", return_value=config_file):
        result = runner.invoke(main, ["profile", "newprofile", "--model", "claude-3-opus", "--temperature", "0.5"])
        assert result.exit_code == 0
        assert "updated" in result.output.lower()


def test_template_list(runner: CliRunner, temp_config_dir: Path) -> None:
    """Test listing templates."""
    config_file = temp_config_dir / "config.yaml"
    test_config = {
        "version": "1.0",
        "profiles": {},
        "templates": DEFAULT_TEMPLATES,
    }
    with config_file.open("w") as f:
        yaml.dump(test_config, f)

    with patch("claude_config_cli.main.get_config_path", return_value=config_file):
        result = runner.invoke(main, ["template"])
        assert result.exit_code == 0
        assert "coding" in result.output
        assert "creative" in result.output
        assert "analysis" in result.output


def test_apply_template(runner: CliRunner, temp_config_dir: Path) -> None:
    """Test applying a template."""
    config_file = temp_config_dir / "config.yaml"
    test_config = {
        "version": "1.0",
        "profiles": {"default": {"model": "claude-3-5-sonnet"}},
        "templates": DEFAULT_TEMPLATES,
    }
    with config_file.open("w") as f:
        yaml.dump(test_config, f)

    with patch("claude_config_cli.main.get_config_path", return_value=config_file):
        result = runner.invoke(main, ["apply", "coding", "--profile", "default"])
        assert result.exit_code == 0
        assert "Applied template" in result.output


def test_apply_template_dry_run(runner: CliRunner, temp_config_dir: Path) -> None:
    """Test applying a template with dry-run."""
    config_file = temp_config_dir / "config.yaml"
    test_config = {
        "version": "1.0",
        "profiles": {"default": {"model": "claude-3-5-sonnet"}},
        "templates": DEFAULT_TEMPLATES,
    }
    with config_file.open("w") as f:
        yaml.dump(test_config, f)

    with patch("claude_config_cli.main.get_config_path", return_value=config_file):
        result = runner.invoke(main, ["apply", "coding", "--profile", "default", "--dry-run"])
        assert result.exit_code == 0
        assert "Dry run - no changes applied" in result.output


def test_validate_command(runner: CliRunner, temp_config_dir: Path) -> None:
    """Test validate command."""
    config_file = temp_config_dir / "config.yaml"
    test_config = {
        "version": "1.0",
        "profiles": {"default": {"model": "claude-3-5-sonnet", "temperature": 0.2}},
        "settings": {"auto_approve": False},
    }
    with config_file.open("w") as f:
        yaml.dump(test_config, f)

    with patch("claude_config_cli.main.get_config_path", return_value=config_file):
        result = runner.invoke(main, ["validate", "--profile", "default"])
        assert result.exit_code == 0
        assert "valid" in result.output.lower()


def test_show_command(runner: CliRunner, temp_config_dir: Path) -> None:
    """Test show command."""
    config_file = temp_config_dir / "config.yaml"
    test_config = {"version": "1.0", "profiles": {"default": {"model": "claude"}}}
    with config_file.open("w") as f:
        yaml.dump(test_config, f)

    with patch("claude_config_cli.main.get_config_path", return_value=config_file):
        result = runner.invoke(main, ["show"])
        assert result.exit_code == 0
        assert "claude" in result.output


def test_setting_get(runner: CliRunner, temp_config_dir: Path) -> None:
    """Test getting a setting."""
    config_file = temp_config_dir / "config.yaml"
    test_config = {"version": "1.0", "log_level": "debug"}
    with config_file.open("w") as f:
        yaml.dump(test_config, f)

    with patch("claude_config_cli.main.get_config_path", return_value=config_file):
        result = runner.invoke(main, ["setting", "log_level"])
        assert result.exit_code == 0
        assert "log_level: debug" in result.output


def test_setting_set(runner: CliRunner, temp_config_dir: Path) -> None:
    """Test setting a value."""
    config_file = temp_config_dir / "config.yaml"
    test_config = {"version": "1.0", "settings": {}}
    with config_file.open("w") as f:
        yaml.dump(test_config, f)

    with patch("claude_config_cli.main.get_config_path", return_value=config_file):
        result = runner.invoke(main, ["setting", "auto_approve", "true"])
        assert result.exit_code == 0
        assert "Set 'auto_approve' = True" in result.output


def test_setting_set_json(runner: CliRunner, temp_config_dir: Path) -> None:
    """Test setting a JSON value."""
    config_file = temp_config_dir / "config.yaml"
    test_config = {"version": "1.0", "settings": {}}
    with config_file.open("w") as f:
        yaml.dump(test_config, f)

    with patch("claude_config_cli.main.get_config_path", return_value=config_file):
        result = runner.invoke(main, ["setting", "complex", '{"key": "value"}'])
        assert result.exit_code == 0
        assert "Set 'complex' = {'key': 'value'}" in result.output


def test_invalid_temperature(runner: CliRunner, temp_config_dir: Path) -> None:
    """Test that invalid temperature is rejected."""
    config_file = temp_config_dir / "config.yaml"
    test_config = {"version": "1.0", "profiles": {}}
    with config_file.open("w") as f:
        yaml.dump(test_config, f)

    with patch("claude_config_cli.main.get_config_path", return_value=config_file):
        result = runner.invoke(main, ["profile", "test", "--temperature", "3.0"])
        assert result.exit_code == 0
        assert "Temperature must be between 0 and 2" in result.output


def test_invalid_max_tokens(runner: CliRunner, temp_config_dir: Path) -> None:
    """Test that invalid max_tokens is rejected."""
    config_file = temp_config_dir / "config.yaml"
    test_config = {"version": "1.0", "profiles": {}}
    with config_file.open("w") as f:
        yaml.dump(test_config, f)

    with patch("claude_config_cli.main.get_config_path", return_value=config_file):
        result = runner.invoke(main, ["profile", "test", "--max-tokens", "0"])
        assert result.exit_code == 0
        assert "Max tokens must be >= 1" in result.output
