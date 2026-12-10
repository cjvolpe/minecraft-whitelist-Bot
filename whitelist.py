from uuid import UUID

import requests
import os
from urllib.parse import quote_plus
import asyncio
import json
import websockets


ws = None
lock = asyncio.Lock()


async def connect():
    global ws
    token = os.environ["MANAGEMENT_SERVER_SECRET"]

    uri = "ws://localhost:25585"
    ws = await websockets.connect(
        uri,
        additional_headers={"Authorization": f"Bearer {token}"}
    )
    print("connected to minecraft")
    asyncio.create_task(listener())

async def listener():
    global ws
    async for message in ws:
        data = json.loads(message)
        print(data)

async def send_request(method, params):
    global ws, lock
    async with lock:
        payload = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": method,
            "params": params
        }
        await ws.send(json.dumps(payload))


async def add_java_player(username: str):
    await real_user(username)
    await send_request("minecraft:allowlist/add", [[{"name": username}]])


async def add_bedrock_player(username: str):
    xuid = await get_xuid(username)
    player_uuid = xuid_to_uuid(xuid)
    await send_request("minecraft:allowlist/add", [[{
        "id": player_uuid,
        "name": f".{username}"
    }]])
    return player_uuid


async def real_user(username: str) -> bool:
    parsed_url: str = (f"https://api.mojang.com/users/profiles/minecraft/{quote_plus(username)}")
    res = requests.get(url= parsed_url)
    return not(res.status_code >= 400)

async def get_xuid(bedrock_username: str):
    xblio_url: str = f"https://api.xbl.io/v2/search/{quote_plus(bedrock_username)}"
    headers = {
        'X-Authorization': os.environ["API_KEY"]
    }
    response = requests.get(xblio_url, headers=headers)
    for person in response.json()["content"]["people"]:
        if person["uniqueModernGamertag"].lower() == bedrock_username.lower():
            return person["xuid"]
    return None

def xuid_to_uuid(xuid: int) -> str:
    return str(UUID(int=int(xuid)))
