"""Provision the non-owner login for the local Compose stack after migrations."""

import os

from psycopg import connect, sql
from sqlalchemy.engine import make_url


def main() -> None:
    owner_url = make_url(os.environ["DATABASE_URL"]).set(drivername="postgresql")
    login = "vaidya_runtime"
    password = os.environ["POSTGRES_APP_PASSWORD"]
    if len(password) < 24:
        raise SystemExit("POSTGRES_APP_PASSWORD must contain at least 24 characters.")

    with (
        connect(owner_url.render_as_string(hide_password=False)) as connection,
        connection.cursor() as cursor,
    ):
        cursor.execute("SELECT 1 FROM pg_roles WHERE rolname = %s", (login,))
        action = sql.SQL("ALTER") if cursor.fetchone() else sql.SQL("CREATE")
        cursor.execute(
            sql.SQL(
                "{} ROLE {} LOGIN INHERIT NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS PASSWORD {}"
            ).format(action, sql.Identifier(login), sql.Literal(password))
        )
        cursor.execute(sql.SQL("GRANT vaidya_app TO {}").format(sql.Identifier(login)))


if __name__ == "__main__":
    main()
