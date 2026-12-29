"""Build the PostgreSQL URL for local Compose from separate environment values."""

import os
import sys
from collections.abc import Mapping

from sqlalchemy.engine import URL


def database_url(environment: Mapping[str, str]) -> URL:
    username = environment.get("COMPOSE_DB_USER")
    password = environment.get("COMPOSE_DB_PASSWORD")
    database = environment.get("COMPOSE_DB_NAME")
    if not username or not password or not database:
        raise ValueError("Compose database credentials are incomplete. Run make setup.")
    return URL.create(
        "postgresql+psycopg",
        username=username,
        password=password,
        host="postgres",
        port=5432,
        database=database,
    )


def main() -> None:
    command = sys.argv[1:]
    if not command:
        raise SystemExit("Pass the service command to the Compose entrypoint.")
    try:
        url = database_url(os.environ).render_as_string(hide_password=False)
    except ValueError as exc:
        raise SystemExit(str(exc)) from None
    environment = dict(os.environ)
    environment.pop("COMPOSE_DB_PASSWORD")
    environment["DATABASE_URL"] = url
    # Compose supplies the service command. Request data never reaches these arguments.
    os.execvpe(command[0], command, environment)  # noqa: S606  # nosec B606


if __name__ == "__main__":
    main()
