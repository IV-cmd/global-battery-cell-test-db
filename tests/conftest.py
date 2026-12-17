import os

import pytest

from cellbase.db import connect, create_schema

DSN = os.environ.get("CELLBASE_TEST_DSN", "dbname=cellbase_test")


@pytest.fixture
def dsn():
    return DSN


@pytest.fixture
def conn():
    c = connect(DSN)
    c.execute("DROP SCHEMA public CASCADE")
    c.execute("CREATE SCHEMA public")
    c.commit()
    create_schema(c)
    yield c
    c.close()
