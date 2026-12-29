import pytest
from sqlalchemy.engine import make_url

from app.database.compose_entrypoint import database_url


def test_compose_database_url_encodes_delimiters_in_password() -> None:
    password = "test" + "@:/?#%"
    url = database_url(
        {
            "COMPOSE_DB_USER": "vaidya_runtime",
            "COMPOSE_DB_PASSWORD": password,
            "COMPOSE_DB_NAME": "vaidya",
        }
    )
    parsed = make_url(url.render_as_string(hide_password=False))
    assert parsed.password == password
    assert parsed.username == "vaidya_runtime"
    assert parsed.host == "postgres"
    assert parsed.database == "vaidya"


def test_compose_database_url_requires_credentials() -> None:
    with pytest.raises(ValueError, match="credentials are incomplete"):
        database_url({"COMPOSE_DB_USER": "vaidya_runtime", "COMPOSE_DB_NAME": "vaidya"})
