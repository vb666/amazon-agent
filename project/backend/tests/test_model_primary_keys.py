"""Database portability contracts for autoincrementing model primary keys."""

from sqlalchemy import create_engine, insert, select
from sqlalchemy.dialects import postgresql, sqlite

import app.models  # noqa: F401 - registers every model on Base.metadata
from app.core.database import Base
from app.models.operation_log import OperationLog
from app.models.types import BIGINT_PK


def _autoincrementing_primary_keys():
    return [
        column
        for table in Base.metadata.sorted_tables
        for column in table.primary_key.columns
        if column.autoincrement is True
    ]


def test_autoincrementing_primary_keys_use_portable_bigint_type():
    primary_keys = _autoincrementing_primary_keys()

    assert len(primary_keys) == 13
    for column in primary_keys:
        assert column.type is BIGINT_PK
        assert str(column.type.compile(dialect=sqlite.dialect())) == "INTEGER"
        assert str(column.type.compile(dialect=postgresql.dialect())) == "BIGINT"


def test_portable_bigint_primary_key_autoincrements_on_sqlite():
    engine = create_engine("sqlite:///:memory:")
    OperationLog.__table__.create(engine)

    with engine.begin() as connection:
        connection.execute(
            insert(OperationLog),
            [
                {"user_id": "user-1", "action": "CREATE", "resource_type": "products"},
                {"user_id": "user-1", "action": "UPDATE", "resource_type": "products"},
            ],
        )
        ids = connection.scalars(select(OperationLog.id).order_by(OperationLog.id)).all()

    assert ids == [1, 2]
