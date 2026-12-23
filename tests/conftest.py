import os
from collections.abc import AsyncIterator

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from dotenv import load_dotenv


load_dotenv()

@pytest_asyncio.fixture
async def database_session() -> AsyncIterator[AsyncSession]:
    database_url = os.environ.get("FLUXUS_TEST_DATABASE_URL")
    if not database_url:
        pytest.skip(
            "Set FLUXUS_TEST_DATABASE_URL to an empty, migrated PostgreSQL database"
        )

    engine = create_async_engine(database_url, hide_parameters=True)
    try:
        async with engine.connect() as connection:
            transaction = await connection.begin()
            try:
                async with AsyncSession(
                    bind=connection, join_transaction_mode="create_savepoint"
                ) as session:
                    yield session
            finally:
                await transaction.rollback()
    finally:
        await engine.dispose()
