import os
import requests

BOT_TOKEN = os.environ["7474988653:AAFWBTuj7MxavUxbutdl6XF9vx7T7dPJEKs"]
CHANNEL_CHAT_ID = os.environ["-1002395777330"]
PROJECT_ID = os.environ["appsinstall-4a0b5"]


def get_member_count(chat_id: str) -> int:
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/getChatMemberCount"
    resp = requests.get(url, params={"chat_id": chat_id}, timeout=20)
    resp.raise_for_status()
    data = resp.json()
    if not data.get("ok"):
        raise RuntimeError(f"Telegram API xatosi ({chat_id}): {data}")
    return int(data["result"])


def update_firestore_stats(count: int) -> None:
    doc_url = (
        f"https://firestore.googleapis.com/v1/projects/{PROJECT_ID}"
        f"/databases/(default)/documents/settings/telegram_stats"
        f"?updateMask.fieldPaths=channelSubscribers&updateMask.fieldPaths=groupMembers"
    )
    payload = {
        "fields": {
            "channelSubscribers": {"integerValue": str(count)},
            "groupMembers": {"integerValue": str(count)},
        }
    }
    resp = requests.patch(doc_url, json=payload, timeout=20)
    resp.raise_for_status()


def main() -> None:
    count = get_member_count(CHANNEL_CHAT_ID)
    update_firestore_stats(count)
    print(f"Yangilandi: kanal/guruh soni = {count}")


if __name__ == "__main__":
    main()
