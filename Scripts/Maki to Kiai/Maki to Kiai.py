import requests
import json

# Read config.json
with open("config.json", "r") as f:
    config = json.load(f)
    guild_id = config["guild_id"]
    api_token = config["api_token"]
    use_mock_data = config.get("use_mock_data", False)

base_url = f"https://api.maki.gg/guilds/{guild_id}/leaderboards"
headers = {
    "Authorization": f"Guild {api_token}"
}

global data
if use_mock_data:
    guild_id = "1234567890"
    data = [
        {"user_id": "1234567890", "experience": 1000},
        {"user_id": "0987654321", "experience": 2000},
        {"user_id": "1122334455", "experience": 1500}
    ]

levels = []
page = 1
continue_fetching = True

while continue_fetching:
    # Get data
    if use_mock_data:
        continue_fetching = False
    else:
        params = {
            "field": "experience",
            "page": page
        }
        response = requests.get(base_url, headers=headers, params=params)
        if response.status_code != 200:
            break

        data = response.json()

        # If page empty, we've reached the end
        if not data:
            break

    for entry in data:
        # Reformat for Kiai
        levels.append({
            "userId": entry.get("user_id"),
            "guildId": guild_id,
            "xp": entry.get("experience")
        })

    page += 1

# Create Kiai object
kiai = {
    "levels": levels,
    "guild": {
        "id": guild_id
    }
}

# Save to kiai.json
with open("kiai.json", "w") as f:
    json.dump(kiai, f, indent=2)
