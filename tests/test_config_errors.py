import dataclasses
import json
import sys

import pytest

from glide import config
from glide.cli import main


def test_optional_default_config_files_may_be_absent(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "CONFIG_PATHS", [tmp_path / "absent.toml"])
    assert isinstance(config.load_config(), config.Config)


@pytest.mark.parametrize("kind", ["missing", "directory", "malformed"])
def test_doctor_reports_explicit_config_errors_before_checking_permissions(kind, tmp_path, monkeypatch, capsys):
    path = tmp_path / "glide.toml"
    if kind == "directory":
        path.mkdir()
    elif kind == "malformed":
        path.write_text("provider = [", encoding="utf-8")

    def unexpected_permission_check():
        pytest.fail("an invalid explicit config must stop before permission checks")

    monkeypatch.setattr("glide.cli._perm_checks", unexpected_permission_check)
    assert main(["doctor", "--config", str(path)]) == 2
    captured = capsys.readouterr()
    assert str(path) in captured.err
    assert "config" in captured.err.lower()
    assert captured.out == ""


def test_explicit_config_expands_home(monkeypatch, tmp_path):
    monkeypatch.setenv("HOME", str(tmp_path))
    if sys.platform == "win32":
        monkeypatch.setenv("USERPROFILE", str(tmp_path))
    monkeypatch.delenv("GLIDE_MAX_TURNS", raising=False)
    (tmp_path / "glide-test.toml").write_text("max_turns = 29\n", encoding="utf-8")
    assert config.load_config("~/glide-test.toml").max_turns == 29


@pytest.mark.parametrize(
    ("env_name", "bad_value", "expected"),
    [
        ("GLIDE_FPS", "four", "must be a number"),
        ("GLIDE_FPS", "", "must be a number"),
        ("GLIDE_FPS", "nan", "must be a finite number"),
        ("GLIDE_FPS", "inf", "must be a finite number"),
        ("GLIDE_MAX_TURNS", "abc", "must be an integer"),
        ("GLIDE_MAX_TURNS", "", "must be an integer"),
        ("GLIDE_MAX_TURNS", "3.5", "must be an integer"),
        ("GLIDE_POINTER_MAX_PRESSES", "notanint", "must be an integer"),
        ("GLIDE_POINTER_MAX_SECONDS", "soon", "must be a number"),
    ],
)
def test_invalid_numeric_env_raises_config_error(env_name, bad_value, expected, monkeypatch, tmp_path):
    monkeypatch.setattr(config, "CONFIG_PATHS", [tmp_path / "absent.toml"])
    monkeypatch.setenv(env_name, bad_value)
    with pytest.raises(config.ConfigError, match=f"{env_name} {expected}"):
        config.load_config()


@pytest.mark.parametrize("argv", [["doctor"], ["run", "--dry-run", "--text", "hi"], ["serve"]])
def test_cli_exits_2_on_invalid_numeric_env(argv, monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(config, "CONFIG_PATHS", [tmp_path / "absent.toml"])
    monkeypatch.setenv("GLIDE_FPS", "four")
    assert main(argv) == 2
    captured = capsys.readouterr()
    assert "error: GLIDE_FPS must be a number" in captured.err
    assert captured.out == ""


def test_valid_numeric_env_overrides_load(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "CONFIG_PATHS", [tmp_path / "absent.toml"])
    monkeypatch.setenv("GLIDE_FPS", "4.5")
    monkeypatch.setenv("GLIDE_MAX_TURNS", "12")
    cfg = config.load_config()
    assert cfg.fps == 4.5
    assert cfg.max_turns == 12


@pytest.mark.parametrize(
    ("env", "value"),
    [
        ("GLIDE_MAX_TURNS", "abc"),
        ("GLIDE_FPS", "fast"),
        ("GLIDE_DISPLAY", "main"),
    ],
)
def test_invalid_env_var_raises_config_error(env, value, monkeypatch, tmp_path):
    monkeypatch.setattr(config, "CONFIG_PATHS", [tmp_path / "absent.toml"])
    monkeypatch.setenv(env, value)
    with pytest.raises(config.ConfigError, match=env):
        config.load_config()


def test_cli_reports_invalid_env_var_cleanly(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(config, "CONFIG_PATHS", [tmp_path / "absent.toml"])
    monkeypatch.setenv("GLIDE_MAX_TURNS", "abc")

    assert main(["doctor"]) == 2
    captured = capsys.readouterr()
    assert "GLIDE_MAX_TURNS" in captured.err
    assert captured.out == ""

    assert main(["notes", "--json"]) == 2
    captured = capsys.readouterr()
    payload = json.loads(captured.out)
    assert "GLIDE_MAX_TURNS" in payload["error"]


# Public #2070, #1758: a boolean environment variable is read strictly. Every
# boolean setting the environment can set, with its default.
BOOL_ENVS = [
    ("GLIDE_DRY_RUN", "dry_run", True),
    ("GLIDE_NAMED_PRESS", "named_press", True),
    ("GLIDE_RISK_FAST_PATH", "risk_fast_path", True),
    ("GLIDE_CONFIRMATIONS", "confirmations", True),
    ("GLIDE_DRIVE_ALLOWED", "drive_allowed", False),
    ("GLIDE_DEXTER_ALLOW_CLEARTEXT", "dexter_allow_cleartext", False),
    ("GLIDE_DEXTER_ALLOW_CLEARTEXT", "dexter_allow_cleartext", False),
    ("GLIDE_LOG_SESSIONS", "log_sessions", False),
    ("GLIDE_APP_NOTES", "app_notes", True),
    ("GLIDE_OPENAI_FAST", "openai_fast", False),
]
TRUE_SPELLINGS = ["1", "true", "yes", "on", "TRUE", "Yes", "oN", " 1 ", "\ttrue\n", "  YES", "on\n"]
FALSE_SPELLINGS = ["0", "false", "no", "off", "FALSE", "No", "oFF", " 0 ", "\tfalse\n", "  NO", " False"]
# Blank is refused (public #1089): "" or spaces must not read as false, or
# GLIDE_CONFIRMATIONS="" would turn the confirmations off without a word.
BLANK_VALUES = ["", " ", "   ", "\t", "\n", " \t\n "]


def _no_config(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "CONFIG_PATHS", [tmp_path / "absent.toml"])
    for env, _, _ in BOOL_ENVS:
        monkeypatch.delenv(env, raising=False)


def test_every_bool_field_is_listed():
    defaults = config.Config()
    bools = {f.name for f in dataclasses.fields(defaults) if isinstance(getattr(defaults, f.name), bool)}
    assert bools == {field for _, field, _ in BOOL_ENVS}


@pytest.mark.parametrize(("env", "field", "default"), BOOL_ENVS)
def test_unset_bool_env_keeps_default(env, field, default, monkeypatch, tmp_path):
    _no_config(monkeypatch, tmp_path)
    assert getattr(config.load_config(), field) is default


@pytest.mark.parametrize("raw", TRUE_SPELLINGS)
@pytest.mark.parametrize(("env", "field", "default"), BOOL_ENVS)
def test_bool_env_true_spellings(env, field, default, raw, monkeypatch, tmp_path):
    _no_config(monkeypatch, tmp_path)
    monkeypatch.setenv(env, raw)
    assert getattr(config.load_config(), field) is True


@pytest.mark.parametrize("raw", FALSE_SPELLINGS)
@pytest.mark.parametrize(("env", "field", "default"), BOOL_ENVS)
def test_bool_env_false_spellings(env, field, default, raw, monkeypatch, tmp_path):
    _no_config(monkeypatch, tmp_path)
    monkeypatch.setenv(env, raw)
    assert getattr(config.load_config(), field) is False


@pytest.mark.parametrize("raw", BLANK_VALUES)
@pytest.mark.parametrize(("env", "field", "default"), [e for e in BOOL_ENVS if e[0].startswith("GLIDE_")])
def test_blank_bool_env_is_refused(env, field, default, raw, monkeypatch, tmp_path):
    _no_config(monkeypatch, tmp_path)
    monkeypatch.setenv(env, raw)
    with pytest.raises(config.ConfigError) as err:
        config.load_config()
    message = str(err.value)
    assert message.startswith(f"{env} must be ")
    assert repr(raw) in message


@pytest.mark.parametrize("raw", BLANK_VALUES)
@pytest.mark.parametrize("env", ["GLIDE_DRY_RUN", "GLIDE_CONFIRMATIONS"])
def test_blank_dry_run_or_confirmations_is_refused(env, raw, monkeypatch, tmp_path):
    _no_config(monkeypatch, tmp_path)
    monkeypatch.setenv(env, raw)
    with pytest.raises(config.ConfigError) as err:
        config.load_config()
    assert str(err.value).startswith(f"{env} must be ")
    assert repr(raw) in str(err.value)


@pytest.mark.parametrize("raw", [r for r in BLANK_VALUES if r])
def test_space_only_glide_dexter_cleartext_is_refused(raw, monkeypatch, tmp_path):
    _no_config(monkeypatch, tmp_path)
    monkeypatch.setenv("GLIDE_DEXTER_ALLOW_CLEARTEXT", raw)
    with pytest.raises(config.ConfigError, match="^GLIDE_DEXTER_ALLOW_CLEARTEXT must be "):
        config.load_config()


@pytest.mark.parametrize("raw", ["treu", "ture", "enabled", "y", "n", "2", "-1", "1.0", "maybe", "true!", "t rue"])
@pytest.mark.parametrize(("env", "field", "default"), BOOL_ENVS)
def test_bad_bool_env_names_variable_and_accepted_values(env, field, default, raw, monkeypatch, tmp_path):
    _no_config(monkeypatch, tmp_path)
    monkeypatch.setenv(env, raw)
    with pytest.raises(config.ConfigError) as err:
        config.load_config()
    message = str(err.value)
    assert message.startswith(f"{env} must be ")
    for word in ("1", "true", "yes", "on", "0", "false", "no", "off"):
        assert word in message
    assert "empty" not in message
    assert repr(raw) in message


def test_cli_exits_2_on_bad_bool_env(monkeypatch, tmp_path, capsys):
    _no_config(monkeypatch, tmp_path)
    monkeypatch.setenv("GLIDE_DRY_RUN", "treu")
    assert main(["doctor"]) == 2
    captured = capsys.readouterr()
    assert "GLIDE_DRY_RUN must be 1, true, yes or on" in captured.err
    assert captured.out == ""


@pytest.mark.parametrize(
    ("env", "raw"),
    [
        ("GLIDE_CONFIRMATIONS", ""),
        ("GLIDE_CONFIRMATIONS", "  "),
        ("GLIDE_CONFIRMATIONS", "ture"),
        ("GLIDE_DRY_RUN", ""),
        ("GLIDE_DRY_RUN", "  "),
        ("GLIDE_DRY_RUN", "ture"),
    ],
)
def test_cli_exits_2_on_blank_or_bad_dry_run_or_confirmations(env, raw, monkeypatch, tmp_path, capsys):
    _no_config(monkeypatch, tmp_path)
    monkeypatch.setenv(env, raw)
    assert main(["doctor"]) == 2
    captured = capsys.readouterr()
    assert f"error: {env} must be " in captured.err
    assert captured.out == ""
