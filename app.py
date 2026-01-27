import os
import requests
from fastapi import FastAPI
from fastapi.responses import JSONResponse
import urllib3

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

app = FastAPI()

SLACK_TOKEN = os.environ.get("SLACK_TOKEN")
HEADERS = {"Authorization": f"Bearer {SLACK_TOKEN}"}

@app.get("/connections")
def get_connections():
    data = {}
    try:
        users_resp = requests.get(
            "https://slack.com/api/users.list",
            headers=HEADERS,
            verify=False
        ).json()
        if not users_resp.get("ok"):
            return {"error": "Failed to fetch users", "details": users_resp.get("error")}
        
        users = {}
        for u in users_resp.get("members", []):
            profile = u.get("profile", {})
            users[u["id"]] = {
                "id": u.get("id"),
                "name": u.get("name"),
                "display_name": profile.get("display_name") or u.get("name"),
                "email": profile.get("email"),
                "channels": []
            }

        channels_resp = requests.get(
            "https://slack.com/api/conversations.list?types=public_channel,private_channel",
            headers=HEADERS,
            verify=False
        ).json()
        channels = channels_resp.get("channels", []) if channels_resp.get("ok") else []
        if not channels_resp.get("ok"):
            print(f"Warning: cannot fetch channels: {channels_resp.get('error')}")

        for channel in channels:
            members_resp = requests.get(
                f"https://slack.com/api/conversations.members?channel={channel['id']}",
                headers=HEADERS,
                verify=False
            ).json()
            if members_resp.get("ok"):
                for member_id in members_resp.get("members", []):
                    if member_id in users:
                        users[member_id]["channels"].append(channel["name"])
            else:
                print(f"Skipped channel '{channel.get('name','?')}': {members_resp.get('error')}")

        data = {user["display_name"]: user for user in users.values()}

    except Exception as e:
        return {"error": str(e)}

    return JSONResponse(data)
