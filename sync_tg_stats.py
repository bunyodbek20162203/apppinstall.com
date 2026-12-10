import os
import json
import requests
from google.cloud import firestore
from google.oauth2 import service_account

BOT_TOKEN = os.environ["TG_BOT_TOKEN"].strip()
CHANNEL_ID = os.environ["TG_CHANNEL_ID"].strip()
GROUP_ID = (os.environ.get("TG_GROUP_ID") or CHANNEL_ID).strip()
SITE_URL = "https://t.me/apppinstall"


def get_count(chat_id: str) -> int:
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/getChatMemberCount"
    res = requests.get(url, params={"chat_id": chat_id}, timeout=15).json()
    if not res.get("ok"):
        raise RuntimeError(f"Telegram xatosi ({chat_id}): {res}")
    return int(res["result"])


def send_channel_post(chat_id: str, text: str) -> None:
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    res = requests.post(
        url,
        json={
            "chat_id": chat_id,
            "text": text,
            "parse_mode": "HTML",
            "disable_web_page_preview": True,
        },
        timeout=15,
    ).json()
    if not res.get("ok"):
        raise RuntimeError(f"Post yuborishda xato ({chat_id}): {res}")


def main() -> None:
    subs = get_count(CHANNEL_ID)
    members = get_count(GROUP_ID)

    sa_info = json.loads(os.environ["FIREBASE_SERVICE_ACCOUNT"])
    creds = service_account.Credentials.from_service_account_info(sa_info)
    db = firestore.Client(project=sa_info["project_id"], credentials=creds)

    doc_ref = db.collection("settings").document("telegram_stats")
    snapshot = doc_ref.get()
    prev_data = snapshot.to_dict() if snapshot.exists else {}
    prev_subs = prev_data.get("channelSubscribers")

    doc_ref.set(
        {
            "channelSubscribers": subs,
            "groupMembers": members,
            "updatedAt": firestore.SERVER_TIMESTAMP,
        },
        merge=True,
    )

    if prev_subs is None or int(prev_subs) != subs:
        diff_text = ""
        if prev_subs is not None:
            diff = subs - int(prev_subs)
            sign = "+" if diff > 0 else ""
            diff_text = f" ({sign}{diff})"

        msg = (
            f"📊 <b>Kanal statistikasi yangilandi!</b>\n\n"
            f"📢 Obunachilar soni: <b>{subs}</b>{diff_text}\n"
            f"🔗 Kanal: {SITE_URL}"
        )
        send_channel_post(CHANNEL_ID, msg)
        print(f"Kanalga post yuborildi -> Obunachilar: {subs}{diff_text}")
    else:
        print(f"O'zgarish yo'q -> Kanal: {subs}, Guruh: {members}")


if __name__ == "__main__":
    main()
