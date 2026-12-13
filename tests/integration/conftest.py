"""Every session gets its own throwaway database; the pipeline's database is never touched."""

from __future__ import annotations

import os
import uuid
from contextlib import closing

import psycopg2
import pytest
from psycopg2.extensions import make_dsn

ADMIN_URL = os.getenv("TEST_PG_ADMIN_URL")


def pytest_collection_modifyitems(items):
    for item in items:
        if "tests/integration" in str(item.fspath):
            item.add_marker(pytest.mark.integration)
            if not ADMIN_URL:
                item.add_marker(pytest.mark.skip(reason="TEST_PG_ADMIN_URL not set (see `make test`)"))


def _admin(statement: str) -> None:
    with closing(psycopg2.connect(ADMIN_URL)) as conn:
        conn.autocommit = True
        conn.cursor().execute(statement)


@pytest.fixture(scope="session")
def test_dsn():
    name = f"mam_test_{uuid.uuid4().hex[:10]}"
    _admin(f'create database "{name}"')
    yield make_dsn(ADMIN_URL, dbname=name)
    _admin(f'drop database if exists "{name}" with (force)')


@pytest.fixture
def conn(test_dsn):
    with closing(psycopg2.connect(test_dsn)) as connection:
        with connection:
            connection.cursor().execute("drop schema public cascade; create schema public")
        yield connection
