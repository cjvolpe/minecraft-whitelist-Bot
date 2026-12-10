from uuid import UUID

import discord
from discord.ext import commands
from discord import app_commands
import requests
import os 
from dotenv import load_dotenv
from urllib.parse import quote_plus
import asyncio
import json
import websockets


load_dotenv()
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


    

async def main():
    async with client:
        await connect()
        await client.start(os.environ["TOKEN"])
    

class Client(commands.Bot):
    async def on_ready(self):
        print(f"Logged on as {self.user}!")
        
        try:
            guild= discord.Object(id=os.environ["GUILD_ID"])
            synced = await self.tree.sync(guild=guild)
            print(f"Synced {len(synced)} commands to guild {guild.id}")
        except Exception as e:
            print(f"Error syncing commands: {e}")
            
intents = discord.Intents.default()
intents.message_content = True
client: Client = Client(command_prefix="/", intents= intents)

GUILD_ID = discord.Object(id=int(os.environ["GUILD_ID"]))

@client.tree.command(name="whitelist", description="Whitelists you on the minecraft server!", guild=GUILD_ID)
@app_commands.choices(version=[
    app_commands.Choice(name="Java", value="java"),
    app_commands.Choice(name="bedrock", value="bedrock"),
])
async def whitelist_user(interaction: discord.Interaction, username: str, version: app_commands.Choice[str]):
    match version.value: 
        case("java"):
            if await real_user(username):
                    await send_request("minecraft:allowlist/add", [[{"name": username}]])
                    await interaction.response.send_message(f"You should be whitelisted {username}! Try joining the server.")
            else:
                    await interaction.response.send_message(f"Error: Player {username} does not exist. Maybe check the spelling?")
        case("bedrock"):
            try:
                xuid = await get_xuid(username)
                await send_request("minecraft:allowlist/add", [[{
                    "id": xuid_to_uuid(xuid),
                    "name": f".{username}"
                    }]])
                await interaction.response.send_message(f"You should be whitelisted {username}! Try joining the server.")
                await interaction.response.send_message(xuid_to_uuid(xuid))
            except Exception as e:
                await interaction.response.send_message(e)
    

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





if __name__ == "__main__":
    asyncio.run(main())

 

