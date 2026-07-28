NOT FINISHED! I never got enough information about the APIs to finish this... oh well!

# Maki to Kiai

Fetch experience levels from Maki and convert them to Kiai JSON for importing.

Import into Kiai using the `Kiai (File Upload Required)` source.

## `config.json`

```json
{
  "guild_id": "GUILD_ID_HERE",
  "api_token": "API_TOKEN_HERE",
  "use_mock_data": false
}
```

- **`guild_id`:** The ID of the guild (server) to fetch experience levels from.
- **`api_token`:** You can generate your API key from the [Maki Dashboard](https://maki.gg/dashboard) using the `Connect` module. Requires permission to access your server's leaderboard.
- **`use_mock_data`:** Set to `true` to use mock data instead of fetching from Maki.
