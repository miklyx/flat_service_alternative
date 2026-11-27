import asyncio
import os
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import asyncpg
import httpx
import pytest

import main
import postgres_service
import refresh_flats


class Telegram:
    def __init__(self):
        self.messages = [SimpleNamespace(id=100)]
        self.disconnected = False

    async def get_entity(self, channel):
        return channel

    async def get_messages(self, channel, *, limit, min_id=None):
        return self.messages if min_id is None else [m for m in self.messages if m.id > min_id]

    async def disconnect(self):
        self.disconnected = True


class Redis:
    def __init__(self):
        self.items = {}

    def zadd(self, key, values):
        self.items.update(values)

    def zrange(self, key, start, end, withscores=False):
        return list(self.items)

    def close(self):
        pass


def test_health_does_not_refresh(monkeypatch):
    refresh = AsyncMock(side_effect=RuntimeError("health must not trigger a refresh"))
    monkeypatch.setattr(main, "refresh_flats", refresh)

    async def run():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=main.app), base_url="http://test") as client:
            assert (await client.get("/health")).status_code == 200
            assert (await client.head("/health")).status_code == 200

    asyncio.run(run())
    refresh.assert_not_awaited()


def test_new_database_only_collects_new_messages(monkeypatch):
    database_url = os.environ.get("FLATS_TEST_DATABASE_URL")
    if not database_url:
        pytest.skip("Set FLATS_TEST_DATABASE_URL to an isolated test database")

    async def run():
        schema = "flats_test_" + uuid4().hex
        admin = await asyncpg.connect(database_url)
        await admin.execute(f'CREATE SCHEMA "{schema}"')
        conn = await asyncpg.connect(database_url, server_settings={"search_path": schema})
        telegram = Telegram()
        redis = Redis()

        async def open_telegram():
            return telegram

        async def open_redis():
            return redis

        async def open_database():
            connection = await asyncpg.connect(database_url, server_settings={"search_path": schema})
            await postgres_service.create_table_messages24(connection)
            await postgres_service.create_table_last24(connection)
            return connection

        monkeypatch.setattr(refresh_flats, "CHANNEL_USERNAME", "berlin_apartment_bot")
        monkeypatch.setattr(refresh_flats, "telegram_client", open_telegram)
        monkeypatch.setattr(refresh_flats, "init_pg", open_database)
        monkeypatch.setattr(refresh_flats, "init_redis", open_redis)
        try:
            assert await refresh_flats.refresh_flats() == 0
            assert await conn.fetchval("SELECT count(*) FROM messages24") == 0
            assert await conn.fetchval("SELECT message_id FROM last_message24") == 100
            telegram.messages = [
                SimpleNamespace(id=102, raw_text="not an advertisement", date=datetime.now(timezone.utc)),
                SimpleNamespace(
                    id=101,
                    raw_text="Flat\nPrice: 1000\nSize: 50\nLocation: Berlin https://example.com/1",
                    date=datetime.now(timezone.utc),
                ),
            ]
            assert await refresh_flats.refresh_flats() == 1
            assert await conn.fetchval("SELECT count(*) FROM messages24") == 1
            assert await conn.fetchval("SELECT message_id FROM last_message24") == 102
            assert len(redis.items) == 1
            redis.items.clear()
            assert await refresh_flats.refresh_flats() == 0
            assert await conn.fetchval("SELECT count(*) FROM messages24") == 1
            assert len(redis.items) == 1
            assert telegram.disconnected
        finally:
            await conn.close()
            await admin.execute(f'DROP SCHEMA "{schema}" CASCADE')
            await admin.close()

    asyncio.run(run())
