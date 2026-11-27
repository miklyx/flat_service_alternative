import asyncio
import logging
import os
from dotenv import load_dotenv

from database_service import init_redis, insert_into_redis_sorted

from telegram_client import telegram_client
from telegram_service import read_channel

from postgres_service import (
 
    insert_into_postgres,
    init_pg,
    init_last_message,
    get_last_message_id,
    get_recent_flats,
    update_last_message_id,
)

load_dotenv()

CHANNEL_USERNAME = os.environ.get("PY_CHANNEL_USERNAME")
logger = logging.getLogger("uvicorn.error")
_refresh_lock = asyncio.Lock()


async def refresh_flats(max_count=40, count=40):
    async with _refresh_lock:
        client = await telegram_client()
        try:
            p = await init_pg()
            try:
                last_id_pg = await get_last_message_id(p, CHANNEL_USERNAME)
                if last_id_pg is None:
                    messages = await client.get_messages(CHANNEL_USERNAME, limit=1)
                    latest_id = messages[0].id if messages else 0
                    await init_last_message(p, CHANNEL_USERNAME, latest_id)
                    logger.info("Initialized Telegram checkpoint without importing historical messages")
                    return 0
                flats, latest_id = await read_channel(client, last_id_pg, CHANNEL_USERNAME)
                async with p.transaction():
                    for flat in flats:
                        await insert_into_postgres(p, flat)
                    await update_last_message_id(p, latest_id, CHANNEL_USERNAME)
                recent_flats = await get_recent_flats(p, max_count)
                r = await init_redis()
                try:
                    for flat in recent_flats:
                        await insert_into_redis_sorted(r, "flats_sorted_set", flat, max_count)
                finally:
                    r.close()
                logger.info("Telegram refresh completed: %d listings", len(flats))
                return len(flats)
            finally:
                await p.close()
        finally:
            await client.disconnect()


    
