import os
import json
import html
import requests
from deep_translator import GoogleTranslator
from google.cloud import firestore
from google.oauth2 import service_account

BOT_TOKEN = os.environ["TG_BOT_TOKEN"].strip()
CHANNEL_ID = os.environ["TG_CHANNEL_ID"].strip()
GROUP_ID = (os.environ.get("TG_GROUP_ID") or CHANNEL_ID).strip()
DEFAULT_SITE_URL = "https://bunyodbek20162203.github.io/apppinstall.com/"
APPS_COLLECTION = "apps"


def get_count(chat_id: str) -> int:
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/getChatMemberCount"
    res = requests.get(url, params={"chat_id": chat_id}, timeout=15).json()
    if not res.get("ok"):
        raise RuntimeError(f"Telegram xatosi ({chat_id}): {res}")
    return int(res["result"])


def send_tg_message(chat_id: str, text: str) -> None:
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    res = requests.post(
        url,
        json={
            "chat_id": chat_id,
            "text": text,
            "parse_mode": "HTML",
            "disable_web_page_preview": False,
        },
        timeout=15,
    ).json()
    if not res.get("ok"):
        raise RuntimeError(f"Xabar yuborishda xato ({chat_id}): {res}")


def send_to_targets(text: str) -> None:
    send_tg_message(CHANNEL_ID, text)
    if GROUP_ID and GROUP_ID != CHANNEL_ID:
        send_tg_message(GROUP_ID, text)


def translate_text(text: str, target_lang: str) -> str:
    clean = (text or "").strip()
    if not clean:
        return ""
    try:
        translated = GoogleTranslator(source="auto", target=target_lang).translate(clean)
        return translated or clean
    except Exception:
        return clean


def first_non_empty(data: dict, keys: list[str]) -> str:
    for key in keys:
        val = data.get(key)
        if val is not None and str(val).strip():
            return str(val).strip()
    return ""


def check_and_post_new_apps(db: firestore.Client) -> None:
    docs = db.collection(APPS_COLLECTION).stream()

    for doc in docs:
        data = doc.to_dict() or {}
        name = first_non_empty(data, ["name", "title", "appName"])
        if not name:
            continue

        version = first_non_empty(data, ["version", "ver"]) or "1.0"
        desc = first_non_empty(data, ["description", "desc", "about"])
        what_it_does = first_non_empty(
            data,
            ["whatItDoes", "what_it_does", "capabilities", "functions", "features", "purpose", "role"],
        )
        size = first_non_empty(data, ["size", "fileSize"])
        category = first_non_empty(data, ["category", "cat"])
        app_link = (
            first_non_empty(data, ["url", "link", "siteUrl", "site_url", "website", "downloadUrl"])
            or DEFAULT_SITE_URL
        )

        if str(data.get("announcedVersion") or "") == version:
            continue

        safe_name = html.escape(name)
        safe_ver = html.escape(version)
        safe_size = html.escape(size)
        safe_link = html.escape(app_link)

        desc_ru = html.escape(translate_text(desc, "ru")) if desc else ""
        desc_uz = html.escape(translate_text(desc, "uz")) if desc else ""
        desc_en = html.escape(translate_text(desc, "en")) if desc else ""

        what_ru = html.escape(translate_text(what_it_does, "ru")) if what_it_does else ""
        what_uz = html.escape(translate_text(what_it_does, "uz")) if what_it_does else ""
        what_en = html.escape(translate_text(what_it_does, "en")) if what_it_does else ""

        cat_ru = html.escape(translate_text(category, "ru")) if category else ""
        cat_uz = html.escape(translate_text(category, "uz")) if category else ""
        cat_en = html.escape(translate_text(category, "en")) if category else ""

        ru_block = (
            f"🇷🇺 <b>Новое приложение на сайте!</b>\n"
            f"📱 <b>Название:</b> {safe_name}\n"
            f"🏷 <b>Версия:</b> {safe_ver}\n"
            + (f"📂 <b>Категория:</b> {cat_ru}\n" if cat_ru else "")
            + (f"📦 <b>Размер:</b> {safe_size}\n" if safe_size else "")
            + (f"⚙️ <b>Что делает:</b> {what_ru}\n" if what_ru else "")
            + (f"📝 <b>Описание:</b> {desc_ru}\n" if desc_ru else "")
            + f"🔗 <b>Ссылка:</b> {safe_link}"
        )

        uz_block = (
            f"🇺🇿 <b>Saytga yangi ilova qo‘shildi!</b>\n"
            f"📱 <b>Nomi:</b> {safe_name}\n"
            f"🏷 <b>Versiyasi:</b> {safe_ver}\n"
            + (f"📂 <b>Kategoriya:</b> {cat_uz}\n" if cat_uz else "")
            + (f"📦 <b>Hajmi:</b> {safe_size}\n" if safe_size else "")
            + (f"⚙️ <b>Nima qiladi:</b> {what_uz}\n" if what_uz else "")
            + (f"📝 <b>Ma’lumot:</b> {desc_uz}\n" if desc_uz else "")
            + f"🔗 <b>Sayt havolasi:</b> {safe_link}"
        )

        en_block = (
            f"🇬🇧 <b>New app added to the site!</b>\n"
            f"📱 <b>Name:</b> {safe_name}\n"
            f"🏷 <b>Version:</b> {safe_ver}\n"
            + (f"📂 <b>Category:</b> {cat_en}\n" if cat_en else "")
            + (f"📦 <b>Size:</b> {safe_size}\n" if safe_size else "")
            + (f"⚙️ <b>What it does:</b> {what_en}\n" if what_en else "")
            + (f"📝 <b>Description:</b> {desc_en}\n" if desc_en else "")
            + f"🔗 <b>Site link:</b> {safe_link}"
        )

        full_post = (
            f"{ru_block}\n\n"
            f"━━━━━━━━━━━━━━\n\n"
            f"{uz_block}\n\n"
            f"━━━━━━━━━━━━━━\n\n"
            f"{en_block}"
        )

        send_to_targets(full_post)
        doc.reference.set({"announcedVersion": version}, merge=True)
        print(f"Kanal va guruhga e'lon yuborildi -> {name} (v{version})")


def main() -> None:
    subs = get_count(CHANNEL_ID)
    members = get_count(GROUP_ID)

    sa_info = json.loads(os.environ["FIREBASE_SERVICE_ACCOUNT"])
    creds = service_account.Credentials.from_service_account_info(sa_info)
    db = firestore.Client(project=sa_info["project_id"], credentials=creds)

    stats_ref = db.collection("settings").document("telegram_stats")
    snapshot = stats_ref.get()
    prev_data = snapshot.to_dict() if snapshot.exists else {}
    prev_subs = prev_data.get("channelSubscribers")

    stats_ref.set(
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

        stats_msg = (
            f"📊 <b>Statistika yangilandi:</b>\n"
            f"📢 Kanal obunachilari: <b>{subs}</b>{diff_text}\n"
            f"💬 Guruh a’zolari: <b>{members}</b>\n"
            f"🔗 {DEFAULT_SITE_URL}"
        )
        send_to_targets(stats_msg)
        print(f"Kanal va guruhga statistika yuborildi -> Kanal: {subs}{diff_text}")
    else:
        print(f"Obunachilar o'zgarmadi -> Kanal: {subs}")

    check_and_post_new_apps(db)


if __name__ == "__main__":
    main()
