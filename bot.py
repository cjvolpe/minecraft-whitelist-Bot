import discord
from discord.ext import commands
from discord import app_commands
import os 
from dotenv import load_dotenv
import asyncio

from whitelist import add_bedrock_player, add_java_player, connect


load_dotenv()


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
    app_commands.Choice(name="Bedrock", value="bedrock"),
])
async def whitelist_user(interaction: discord.Interaction, username: str, version: app_commands.Choice[str]):
    match version.value:
        case("java"):
            try:
                await add_java_player(username)
                await interaction.response.send_message(f"You should be whitelisted {username}! Try joining the server.")
            except Exception as e:
                await interaction.response.send_message(e)
        case("bedrock"):
            try:
                player_uuid = await add_bedrock_player(username)
                await interaction.response.send_message(f"You should be whitelisted {username}! Try joining the server.")
            except Exception as e:
                await interaction.response.send_message(e)


if __name__ == "__main__":
    asyncio.run(main())
