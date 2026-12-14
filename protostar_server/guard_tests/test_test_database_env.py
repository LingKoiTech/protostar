"""Configuration boundaries that run without PostgreSQL or database fixtures."""

import os
from pathlib import Path
import runpy
import subprocess
import sys

import pytest

from test_database_env import assert_database_name, load_test_environment


SERVER_DIR = Path(__file__).resolve().parents[1]
REPO = SERVER_DIR.parent
RUNNER = REPO / "docs" / "temp" / "run_007_db_tests.py"
VALID_URL = "postgresql+psycopg://tester:local%40password@127.0.0.1:55432/protostar_test_guard?sslmode=disable"


def write_config(tmp_path, content=None):
    path = tmp_path / "selected.env"
    path.write_text(content or f"TEST_DATABASE_URL={VALID_URL}\n", encoding="utf-8")
    return path


def test_dotenv_syntax_and_file_precedence(tmp_path):
    path = write_config(
        tmp_path,
        "\ufeff# Local test settings\n"
        f"export TEST_DATABASE_URL='{VALID_URL}' # local selection\n"
        'SECRET_KEY="local # quoted secret"\n'
        "ADMIN_PASSWORD='literal ${INHERITED_SECRET}'\n",
    )
    config = load_test_environment(tmp_path, {
        "PROTOSTAR_TEST_ENV_FILE": str(path),
        "TEST_DATABASE_URL": "postgresql+psycopg://unsafe@remote/production",
        "INHERITED_SECRET": "must-not-be-expanded",
    })
    assert config.database_name == "protostar_test_guard"
    assert config.database_url.password == "local@password"
    assert config.values["SECRET_KEY"] == "local # quoted secret"
    assert config.values["ADMIN_PASSWORD"] == "literal ${INHERITED_SECRET}"


@pytest.mark.parametrize("explicit", ["missing.env", "", "   "])
def test_explicit_missing_or_empty_file_never_falls_back(tmp_path, explicit):
    (tmp_path / ".env.test").write_text(f"TEST_DATABASE_URL={VALID_URL}", encoding="utf-8")
    selected = str(tmp_path / explicit) if explicit.strip() else explicit
    with pytest.raises(RuntimeError):
        load_test_environment(tmp_path, {"PROTOSTAR_TEST_ENV_FILE": selected, "TEST_DATABASE_URL": VALID_URL})


def test_environment_and_production_file_are_never_target_fallbacks(tmp_path):
    (tmp_path / ".env").write_text(f"DATABASE_URL={VALID_URL}", encoding="utf-8")
    with pytest.raises(RuntimeError, match="does not exist"):
        load_test_environment(tmp_path, {"TEST_DATABASE_URL": VALID_URL})
    (tmp_path / ".env.test").write_text("SECRET_KEY=local", encoding="utf-8")
    with pytest.raises(RuntimeError, match="must be set"):
        load_test_environment(tmp_path, {"TEST_DATABASE_URL": VALID_URL})


@pytest.mark.parametrize("relative", [".env", "protostar_server/.env"])
def test_production_env_cannot_be_selected(tmp_path, relative):
    path = tmp_path / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"TEST_DATABASE_URL={VALID_URL}", encoding="utf-8")
    with pytest.raises(RuntimeError, match="production .env"):
        load_test_environment(tmp_path, {"PROTOSTAR_TEST_ENV_FILE": str(path)})


@pytest.mark.parametrize("url", [
    "postgresql+psycopg://tester@remote/protostar_test_guard",
    "postgresql+psycopg://tester@127.0.0.1/production",
    "postgresql+psycopg://tester@/protostar_test_guard",
    "postgresql+psycopg://127.0.0.1/protostar_test_guard",
    "sqlite:///protostar_test_guard",
    "postgresql+psycopg://tester@127.0.0.1/protostar_test_guard?host=remote",
    "postgresql+psycopg://tester@127.0.0.1/protostar_test_guard?hostaddr=192.0.2.1",
    "postgresql+psycopg://tester@127.0.0.1/protostar_test_guard?service=production",
    "postgresql+psycopg://tester@127.0.0.1/protostar_test_guard?dbname=production",
    "postgresql+psycopg://tester:private-sentinel@127.0.0.1:bad/protostar_test_guard",
])
def test_unsafe_targets_fail_without_exposing_credentials(tmp_path, url):
    path = write_config(tmp_path, f"TEST_DATABASE_URL={url}\n")
    with pytest.raises(RuntimeError) as error:
        load_test_environment(tmp_path, {"PROTOSTAR_TEST_ENV_FILE": str(path)})
    assert "private-sentinel" not in str(error.value)


def test_production_identity_is_compared_without_password_or_driver(tmp_path):
    (tmp_path / ".env").write_text(
        "DATABASE_URL=postgresql://other:production-secret@localhost:55432/protostar_test_guard",
        encoding="utf-8",
    )
    path = write_config(tmp_path)
    with pytest.raises(RuntimeError, match="production database identity"):
        load_test_environment(tmp_path, {"PROTOSTAR_TEST_ENV_FILE": str(path)})


def test_malformed_production_url_fails_closed_privately(tmp_path):
    (tmp_path / ".env").write_text("DATABASE_URL=production-secret", encoding="utf-8")
    path = write_config(tmp_path)
    with pytest.raises(RuntimeError) as error:
        load_test_environment(tmp_path, {"PROTOSTAR_TEST_ENV_FILE": str(path)})
    assert "production-secret" not in str(error.value)


def test_children_use_file_settings_and_cannot_inherit_libpq_routing(tmp_path):
    path = write_config(tmp_path, f"TEST_DATABASE_URL={VALID_URL}\nSECRET_KEY=file-secret\n")
    config = load_test_environment(tmp_path, {"PROTOSTAR_TEST_ENV_FILE": str(path)})
    child = config.child_environment({
        "PATH": "keep", "PGSERVICE": "production", "PGHOSTADDR": "192.0.2.1",
        "PGPASSWORD": "private", "SECRET_KEY": "old", "ADMIN_PASSWORD": "old",
        "DATABASE_URL": "old", "TEST_DATABASE_URL": "old",
        "TEST_ADMIN_DATABASE_URL": "old",
    })
    assert child["PATH"] == "keep"
    assert child["DATABASE_URL"] == config.url == child["TEST_DATABASE_URL"]
    assert child["SECRET_KEY"] == "file-secret"
    assert "ADMIN_PASSWORD" not in child
    assert "TEST_ADMIN_DATABASE_URL" not in child
    assert not any(key.upper().startswith("PG") for key in child)


@pytest.mark.parametrize("admin", [
    "", "postgresql://tester@remote:55432/postgres",
    "postgresql://tester@127.0.0.1:55433/postgres",
    "postgresql://tester@127.0.0.1:55432/production",
    "postgresql://tester@127.0.0.1:55432/postgres?service=production",
])
def test_runner_admin_target_must_come_from_same_local_instance(tmp_path, admin):
    path = write_config(tmp_path, f"TEST_DATABASE_URL={VALID_URL}\nTEST_ADMIN_DATABASE_URL='{admin}'\n")
    config = load_test_environment(tmp_path, {"PROTOSTAR_TEST_ENV_FILE": str(path)})
    with pytest.raises(RuntimeError):
        config.admin_url()


def test_admin_target_preserves_file_credentials(tmp_path):
    path = write_config(tmp_path, f"TEST_DATABASE_URL={VALID_URL}\n"
                        "TEST_ADMIN_DATABASE_URL=postgresql://tester:local%40password@localhost:55432/postgres\n")
    config = load_test_environment(tmp_path, {"PROTOSTAR_TEST_ENV_FILE": str(path)})
    assert config.admin_url().password == "local@password"
    assert config.admin_url().database == "postgres"


@pytest.mark.parametrize("actual", ["postgres", "protostar_test_other", "production"])
def test_connected_database_must_match_exact_configured_name(actual):
    with pytest.raises(RuntimeError):
        assert_database_name(actual, "protostar_test_guard")


def test_connected_database_accepts_exact_isolated_name():
    assert_database_name("protostar_test_guard", "protostar_test_guard")


def test_fixture_import_uses_file_target_without_connecting(tmp_path):
    path = write_config(tmp_path, f"TEST_DATABASE_URL={VALID_URL}\nSECRET_KEY=file-secret\n")
    env = os.environ.copy()
    env.update({"PROTOSTAR_TEST_ENV_FILE": str(path), "TEST_DATABASE_URL": "unsafe-residual",
                "DATABASE_URL": "unsafe-residual", "PGHOSTADDR": "192.0.2.1"})
    code = (
        "import os, runpy; "
        "ns = runpy.run_path('tests/conftest.py'); "
        "assert ns['EXPECTED_DB_NAME'] == 'protostar_test_guard'; "
        "assert os.environ['DATABASE_URL'] == ns['TEST_DB_URL']; "
        "assert os.environ['SECRET_KEY'] == 'file-secret'; "
        "assert 'PGHOSTADDR' not in os.environ"
    )
    result = subprocess.run([sys.executable, "-c", code], cwd=SERVER_DIR, env=env,
                            capture_output=True, text=True, timeout=15)
    assert result.returncode == 0, result.stderr


@pytest.mark.skipif(not RUNNER.is_file(), reason="The local docs/temp runner is not part of a source checkout.")
@pytest.mark.parametrize("record", [(16384, None), (16384, "protostar-007-runner-previous")])
def test_runner_refuses_existing_database_even_with_previous_runner_marker(record):
    runner = runpy.run_path(str(RUNNER))
    with pytest.raises(RuntimeError, match="already exists"):
        runner["assert_database_absent"](record)


@pytest.mark.skipif(not RUNNER.is_file(), reason="The local docs/temp runner is not part of a source checkout.")
@pytest.mark.parametrize("exit_code", [0, 7])
def test_runner_preserves_real_subprocess_exit_code(exit_code):
    runner = runpy.run_path(str(RUNNER))
    result = runner["run_command"](
        [sys.executable, "-c", f"raise SystemExit({exit_code})"],
        timeout=5, env=os.environ.copy(), quiet=True,
    )
    assert result == exit_code


@pytest.mark.skipif(not RUNNER.is_file(), reason="The local docs/temp runner is not part of a source checkout.")
def test_runner_bounds_child_process_wait():
    runner = runpy.run_path(str(RUNNER))
    with pytest.raises(subprocess.TimeoutExpired):
        runner["run_command"](
            [sys.executable, "-c", "import time; time.sleep(10)"],
            timeout=0.1, env=os.environ.copy(), quiet=True,
        )


@pytest.mark.parametrize("caller", ["fixture", "runner"])
def test_callers_fail_before_database_access_when_explicit_file_is_missing(tmp_path, caller):
    if caller == "runner" and not RUNNER.is_file():
        pytest.skip("The local docs/temp runner is not part of a source checkout.")
    env = os.environ.copy()
    env.update({"PROTOSTAR_TEST_ENV_FILE": str(tmp_path / "missing.env"), "TEST_DATABASE_URL": VALID_URL})
    command = ([sys.executable, str(RUNNER)] if caller == "runner" else
               [sys.executable, "-c", "import runpy; runpy.run_path('tests/conftest.py')"])
    result = subprocess.run(command, cwd=SERVER_DIR, env=env, capture_output=True, text=True, timeout=15)
    assert result.returncode == (2 if caller == "runner" else 1)
    assert "selected test env file does not exist" in result.stderr
    assert "local%40password" not in result.stderr
