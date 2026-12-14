from dataclasses import dataclass, field
import os
from pathlib import Path
from collections.abc import Mapping

from dotenv import dotenv_values
from sqlalchemy.engine import URL, make_url
from sqlalchemy.exc import ArgumentError


LOCAL_HOSTS = {"127.0.0.1", "localhost"}
CONNECTION_QUERY_KEYS = {
    "sslmode", "sslrootcert", "sslcert", "sslkey", "sslpassword",
    "connect_timeout", "application_name", "channel_binding", "gssencmode",
    "target_session_attrs",
}
TEST_SETTINGS = {"ADMIN_PASSWORD", "SECRET_KEY", "WORKER_BEARER_TOKEN"}


def read_env_file(path: Path) -> dict[str, str]:
    if not path.is_file():
        raise RuntimeError("The selected test env file does not exist.")
    return {
        key: value
        for key, value in dotenv_values(path, encoding="utf-8-sig", interpolate=False).items()
        if value is not None
    }


def parse_database_url(value: str, *, test_database: bool) -> URL:
    try:
        url = make_url(value)
        valid = (
            url.drivername in ({"postgresql+psycopg"} if test_database else {"postgresql", "postgresql+psycopg"})
            and url.host in LOCAL_HOSTS
            and bool(url.username)
            and bool(url.database)
            and 1 <= (url.port or 5432) <= 65535
            and set(url.query) <= CONNECTION_QUERY_KEYS
            and all(isinstance(item, str) for item in url.query.values())
        )
    except (ArgumentError, ValueError, TypeError):
        valid = False
    if not valid:
        raise RuntimeError("Use an explicit local PostgreSQL URL without connection-routing query parameters.")
    if test_database and not url.database.startswith("protostar_test_"):
        raise RuntimeError("The test database name must start with protostar_test_.")
    return url


def database_identity(url: URL) -> tuple[str, int, str | None]:
    host = "127.0.0.1" if url.host in LOCAL_HOSTS else (url.host or "").lower()
    return host, url.port or 5432, url.database


def assert_database_name(actual: str, expected: str) -> None:
    if actual != expected or not actual.startswith("protostar_test_"):
        raise RuntimeError("The connected database is not the configured isolated test database.")


@dataclass(frozen=True)
class TestEnvironment:
    __test__ = False

    path: Path
    values: dict[str, str] = field(repr=False)
    database_url: URL = field(repr=False)

    @property
    def database_name(self) -> str:
        return self.database_url.database

    @property
    def url(self) -> str:
        return self.database_url.render_as_string(hide_password=False)

    def admin_url(self) -> URL:
        value = self.values.get("TEST_ADMIN_DATABASE_URL", "")
        if not value:
            raise RuntimeError("TEST_ADMIN_DATABASE_URL must be set in the selected test env file for the runner.")
        url = parse_database_url(value, test_database=False)
        if url.database != "postgres" or database_identity(url)[:2] != database_identity(self.database_url)[:2]:
            raise RuntimeError("The admin URL must select postgres on the configured local test instance.")
        return url

    def child_environment(self, inherited: Mapping[str, str]) -> dict[str, str]:
        # libpq variables can redirect a URL through PGSERVICE or PGHOSTADDR.
        result = {key: value for key, value in inherited.items() if not key.upper().startswith("PG")}
        result.pop("TEST_ADMIN_DATABASE_URL", None)
        for key in TEST_SETTINGS:
            result.pop(key, None)
            if key in self.values:
                result[key] = self.values[key]
        result["PROTOSTAR_TEST_ENV_FILE"] = str(self.path)
        result["TEST_DATABASE_URL"] = self.url
        result["DATABASE_URL"] = self.url
        return result


def load_test_environment(repo: Path, environment: Mapping[str, str] | None = None) -> TestEnvironment:
    environment = os.environ if environment is None else environment
    explicit = environment.get("PROTOSTAR_TEST_ENV_FILE")
    if explicit is not None and not explicit.strip():
        raise RuntimeError("PROTOSTAR_TEST_ENV_FILE must name an existing local env file.")
    path = Path(explicit).expanduser().resolve() if explicit is not None else (repo / ".env.test").resolve()
    production_paths = (repo / ".env", repo / "protostar_server" / ".env")
    if path in {item.resolve() for item in production_paths}:
        raise RuntimeError("A production .env cannot be selected as the test env file.")
    values = read_env_file(path)
    value = values.get("TEST_DATABASE_URL", "")
    if not value:
        raise RuntimeError("TEST_DATABASE_URL must be set in the selected test env file.")
    url = parse_database_url(value, test_database=True)
    for production_path in production_paths:
        if not production_path.is_file():
            continue
        production_url = read_env_file(production_path).get("DATABASE_URL")
        if production_url:
            try:
                shared_identity = database_identity(make_url(production_url))
            except (ArgumentError, ValueError, TypeError):
                raise RuntimeError("Cannot verify the production database identity.") from None
            if shared_identity == database_identity(url):
                raise RuntimeError("The test database target matches the production database identity.")
    return TestEnvironment(path, values, url)
