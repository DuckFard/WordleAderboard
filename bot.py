import os
import re
import discord
from dotenv import load_dotenv
import database

#1. Setup Environment
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(BASE_DIR, '.env'), override=True)
TOKEN = os.getenv('DISCORD_TOKEN')

if not TOKEN:
    raise RuntimeError("DISCORD_TOKEN is missing. Add it to your .env file.")

#2. Setup Intents
intents = discord.Intents.default()
intents.message_content = True 
client = discord.Client(intents=intents)

# 3. The Logic Function
def parse_wordle_score(message_content):
    pattern = r"Wordle\s+\d+\s+([1-6X])/6\*?"
    match = re.search(pattern, message_content, flags=re.IGNORECASE)
    
    if not match:
        return None  

    score_char = match.group(1).upper()
    points = 0
    guess_value = 0
    is_win = False

    if score_char != 'X':
        is_win = True
        guess_value = int(score_char)
        points = 7 - guess_value 

    return {
        "is_win": is_win,
        "points": points,
        "guesses": guess_value
    }

# 4. Bot Events
@client.event
async def on_ready():
    database.init_db()
    print(f'{client.user} is now tracking Wordles!')

@client.event
async def on_message(message):
    if message.author == client.user or message.author.bot:
        return

    content = message.content.strip()

    if content.lower().startswith('!ping'):
        await message.channel.send('pong')
        return

    if content.lower().startswith('!leaderboard'):
        rows = database.get_leaderboard(limit=10)
        if not rows:
            await message.channel.send('No scores yet. Post a Wordle result to get started.')
            return

        lines = ['Wordle Leaderboard (Top 10):']
        for idx, row in enumerate(rows, start=1):
            lines.append(
                f"{idx}. {row['username']} - {row['total_points']} pts | "
                f"W:{row['games_won']} L:{row['games_failed']}"
            )

        await message.channel.send('\n'.join(lines))
        return

    # Check if the message is a Wordle score
    result = parse_wordle_score(content)
    if result:
        database.update_score(message.author.id, message.author.display_name, result)

        try:
            await message.add_reaction("✅")
        except discord.Forbidden:
            # Bot can still log scores even if it cannot add reactions.
            print('Missing permission to add reactions in this channel.')
        except discord.HTTPException as exc:
            print(f'Failed to add reaction: {exc}')
        
        user = message.author.display_name
        if result['is_win']:
            print(f"Logged: {user} got it in {result['guesses']} ({result['points']} pts)")
        else:
            print(f"Logged: {user} failed (0 pts)")

client.run(TOKEN)