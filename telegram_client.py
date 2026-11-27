import os
from dotenv import load_dotenv

from telethon import TelegramClient
from telethon.sessions import StringSession

load_dotenv()

API_ID = os.environ.get("PY_API_ID")
API_HASH = os.environ.get("PY_API_HASH")
PHONE_NUMBER = os.environ.get("PY_PHONE_NUMBER")
PY_SESSION = os.environ.get("PY_SESSION")


async def telegram_client():
    client = TelegramClient(StringSession(PY_SESSION), int(API_ID), API_HASH)
    try:
        await client.connect()
        if not await client.is_user_authorized():
            raise RuntimeError("Telegram session is not authorized")
        return client
    except Exception:
        await client.disconnect()
        raise
