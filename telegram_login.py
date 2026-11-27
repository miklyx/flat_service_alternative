import asyncio
import os
from pathlib import Path

from dotenv import load_dotenv, set_key
from telethon import TelegramClient
from telethon.sessions import StringSession

ENV_FILE = Path(__file__).resolve().parent / ".env"


async def main():
    if not ENV_FILE.is_file():
        raise FileNotFoundError(f"Missing configuration file: {ENV_FILE}")
    load_dotenv(ENV_FILE)
    api_id = int(os.environ["PY_API_ID"])
    api_hash = os.environ["PY_API_HASH"]
    phone = os.environ["PY_PHONE_NUMBER"]
    async with TelegramClient(StringSession(), api_id, api_hash) as client:
        await client.start(phone=phone)
        if not await client.is_user_authorized():
            raise RuntimeError("Telegram authorization failed")
        set_key(str(ENV_FILE), "PY_SESSION", client.session.save())
    print("Telegram session saved in the local .env file.")


if __name__ == "__main__":
    asyncio.run(main())
