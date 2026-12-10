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
ADMIN_CHAT_ID = os.environ["ADMIN_CHAT_ID"].strip()
SITE_URL = "https://t.me/apppinstall"
APPS_COLLECTION = "apps"  # Firestore'dagi ilovalar kolleksiyasi nomi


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
            "disable_web_page_preview": True,
        },
        timeout=15,
    ).json()
    if not res.get("ok"):
        raise RuntimeError(f"Xabar yuborishda xato ({chat_id}): {res}")


def translate_text(text: str, target_lang: str) -> str:
    clean = (text or "").strip()
    if not clean:
        return "—"
    try:
        return GoogleTranslator(source="auto", target=target_lang).translate(clean)
    except Exception:
        return clean


def check_and_post_new_apps(db: firestore.Client) -> None:
    docs = db.collection(APPS_COLLECTION).stream()

    for doc in docs:
        data = doc.to_dict() or {}
        name = str(data.get("name") or data.get("title") or "").strip()
        if not name:
            continue

        version = str(data.get("version") or "1.0").strip()
        desc = str(data.get("description") or data.get("desc") or "").strip()
        size = str(data.get("size") or "").strip()
        category = str(data.get("category") or "").strip()

        # Shu versiya avval kanalga tashlangan bo'lsa, o'tkazib yuboramiz
        if str(data.get("announcedVersion") or "") == version:
            continue

        # Tarjimalar: RU -> UZ -> EN
        desc_ru = html.escape(translate_text(desc, "ru"))
        desc_uz = html.escape(translate_text(desc, "uz"))
        desc_en = html.escape(translate_text(desc, "en"))

        cat_ru = html.escape(translate_text(category, "ru")) if category else ""
        cat_uz = html.escape(translate_text(category, "uz")) if category else ""
        cat_en = html.escape(translate_text(category, "en")) if category else ""

        safe_name = html.escape(name)
        safe_ver = html.escape(version)
        safe_size = html.escape(size)

        ru_block = (
            f"🇷🇺 <b>Новое приложение на сайте!</b>\n"
            f"📱 <b>Название:</b> {safe_name}\n"
            f"🏷 <b>Версия:</b> {safe_ver}\n"
            + (f"📂 <b>Категория:</b> {cat_ru}\n" if cat_ru else "")
            + (f"📦 <b>Размер:</b> {safe_size}\n" if safe_size else "")
            + f"📝 <b>Описание:</b> {desc_ru}"
        )

        uz_block = (
            f"🇺🇿 <b>Saytga yangi ilova qo‘shildi!</b>\n"
            f"📱 <b>Nomi:</b> {safe_name}\n"
            f"🏷 <b>Versiyasi:</b> {safe_ver}\n"
            + (f"📂 <b>Kategoriya:</b> {cat_uz}\n" if cat_uz else "")
            + (f"📦 <b>Hajmi:</b> {safe_size}\n" if safe_size else "")
            + f"📝 <b>Ma’lumot:</b> {desc_uz}"
        )

        en_block = (
            f"🇬🇧 <b>New app added to the site!</b>\n"
            f"📱 <b>Name:</b> {safe_name}\n"
            f"🏷 <b>Version:</b> {safe_ver}\n"
            + (f"📂 <b>Category:</b> {cat_en}\n" if cat_en else "")
            + (f"📦 <b>Size:</b> {safe_size}\n" if safe_size else "")
            + f"📝 <b>Description:</b> {desc_en}"
        )

        full_post = (
            f"{ru_block}\n\n"
            f"━━━━━━━━━━━━━━\n\n"
            f"{uz_block}\n\n"
            f"━━━━━━━━━━━━━━\n\n"
            f"{en_block}\n\n"
            f"🔗 {SITE_URL}"
        )

        send_tg_message(CHANNEL_ID, full_post)
        doc.reference.set({"announcedVersion": version}, merge=True)
        print(f"Kanalga e'lon yuborildi -> {name} (v{version})")


def main() -> None:
    subs = get_count(CHANNEL_ID)
    members = get_count(GROUP_ID)

    sa_info = json.loads(os.environ["FIREBASE_SERVICE_ACCOUNT"])
    creds = service_account.Credentials.from_service_account_info(sa_info)
    db = firestore.Client(project=sa_info["project_id"], credentials=creds)

    # 1. Statistika faqat sizning shaxsiy chatga yuboriladi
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

        admin_msg = (
            f"📊 <b>Obunachilar statistikasi yangilandi:</b>\n"
            f"📢 Kanal: <b>{subs}</b>{diff_text}\n"
            f"💬 Guruh: <b>{members}</b>"
        )
        send_tg_message(ADMIN_CHAT_ID, admin_msg)
        print(f"Adminga yuborildi -> Kanal: {subs}{diff_text}")
    else:
        print(f"Obunachilar o'zgarmadi -> Kanal: {subs}")

    # 2. Saytdagi yangi ilovalarni RU -> UZ -> EN formatda kanalga tashlash
    check_and_post_new_apps(db)


if __name__ == "__main__":
    main()
