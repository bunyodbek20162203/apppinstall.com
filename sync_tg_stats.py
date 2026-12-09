import os
import json
import requests
from google.cloud import firestore
from google.oauth2 import service_account

BOT_TOKEN = os.environ["TG_BOT_TOKEN"]
CHANNEL_ID = os.environ["TG_CHANNEL_ID"]  # masalan: @apppinstall yoki -100...
GROUP_ID = os.environ.get("TG_GROUP_ID", CHANNEL_ID)

def get_count(chat_id):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/getChatMemberCount"
    res = requests.get(url, params={"chat_id": chat_id}, timeout=15).json()
    if not res.get("ok"):
        raise RuntimeError(f"Telegram xatosi ({chat_id}): {res}")
    return int(res["result"])

subs = get_count(CHANNEL_ID)
members = get_count(GROUP_ID)

sa_info = json.loads(os.environ["FIREBASE_SERVICE_ACCOUNT"])
creds = service_account.Credentials.from_service_account_info(sa_info)
db = firestore.Client(project=sa_info["project_id"], credentials=creds)

db.collection("settings").document("telegram_stats").set({
    "channelSubscribers": subs,
    "groupMembers": members,
    "updatedAt": firestore.SERVER_TIMESTAMP,
}, merge=True)

print(f"Yangilandi -> Kanal: {subs}, Guruh: {members}")
