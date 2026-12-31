import asyncio
import os
import random
import json
import urllib.request
import urllib.parse
from config import API_ID, API_HASH
from telethon import TelegramClient, events
from telethon.network import ConnectionTcpAbridged
from telethon.tl.types import ChatBannedRights
from telethon.tl.functions.channels import EditBannedRequest
from telethon.tl.functions.messages import EditChatDefaultBannedRightsRequest

client = TelegramClient(
    'session_account2',
    API_ID,
    API_HASH,
    connection_retries=None,
    retry_delay=2,
    auto_reconnect=True,
    connection=ConnectionTcpAbridged,
    use_ipv6=False
)

BOT_ACTIVE = True
GROUPS_FILE = "allowed_groups.json"
saved_messages = {}

def load_groups():
    if os.path.exists(GROUPS_FILE):
        try:
            with open(GROUPS_FILE, "r") as f:
                return set(json.load(f))
        except Exception:
            return set()
    return set()

def save_groups(groups):
    with open(GROUPS_FILE, "w") as f:
        json.dump(list(groups), f)

ALLOWED_GROUPS = load_groups()

BANNED_RIGHTS = ChatBannedRights(until_date=None, view_messages=True, send_messages=True)
UNBAN_RIGHTS = ChatBannedRights(until_date=None, view_messages=False, send_messages=False)
MUTED_RIGHTS = ChatBannedRights(until_date=None, view_messages=False, send_messages=True)
UNMUTE_RIGHTS = ChatBannedRights(until_date=None, view_messages=False, send_messages=False)
LOCK_GROUP_RIGHTS = ChatBannedRights(until_date=None, send_messages=True)
UNLOCK_GROUP_RIGHTS = ChatBannedRights(until_date=None, send_messages=False)

POEMS_AND_ADVICE = [
    "📜 بنی‌آدم اعضای یکدیگرند / که در آفرینش ز یک گوهرند\n(سعدی)",
    "✨ هر که بامش بیش، برفش بیشتر.",
    "🌿 زندگی کوتاه‌تر از آن است که کینه به دل بگیریم؛ مهربان باشیم.",
    "📜 توانا بود هر که دانا بود / ز دانش دل پیر برنا بود\n(فردوسی)",
    "💡 موفقیت نتیجه تکرار کارهای کوچک و درست در هر روز است."
]

# ۱. روشن، خاموش و مدیریت گروپ‌های مجاز
@client.on(events.NewMessage(outgoing=True, pattern=r'^\.(روشن|خاموش|بیدار|خاموش کامل|اضافه|حذف)$'))
async def control_bot(event):
    global BOT_ACTIVE
    cmd = event.pattern_match.group(1)
    if cmd == "خاموش":
        BOT_ACTIVE = False
        await event.edit("😴 ربات موقتاً **خاموش** شد. برای روشن شدن بنویسید `.روشن`")
    elif cmd == "روشن":
        BOT_ACTIVE = True
        await event.edit("⚡ ربات دوباره **روشن** شد!")
    elif cmd == "بیدار":
        status = "روشن ✅" if BOT_ACTIVE else "خاموش 😴"
        await event.edit(f"🤖 وضعیت ربات: **{status}**\n📋 تعداد گروپ‌های فعال: {len(ALLOWED_GROUPS)}")
    elif cmd == "خاموش کامل":
        await event.edit("🛑 ربات به طور کامل از ترموکس بسته شد.")
        await client.disconnect()
    elif cmd == "اضافه":
        if event.is_group:
            ALLOWED_GROUPS.add(event.chat_id)
            save_groups(ALLOWED_GROUPS)
            await event.edit("✅ این گروپ به لیست گروپ‌های مجاز اضافه شد.")
        else:
            await event.edit("⚠️ این دستور فقط داخل گروپ کار می‌کند.")
    elif cmd == "حذف":
        if event.is_group:
            ALLOWED_GROUPS.discard(event.chat_id)
            save_groups(ALLOWED_GROUPS)
            await event.edit("🗑 این گروپ از لیست مجاز حذف شد.")
        else:
            await event.edit("⚠️ این دستور فقط داخل گروپ کار می‌کند.")

# ۲. محافظ پی‌وی و ذخیره پیام/مدیا
@client.on(events.NewMessage(incoming=True))
async def pv_guard(event):
    if not BOT_ACTIVE or not event.is_private:
        return
    if event.raw_text:
        saved_messages[event.id] = (event.sender_id, event.raw_text)
        if len(saved_messages) > 500:
            saved_messages.pop(next(iter(saved_messages)))

    if event.media and getattr(event.media, 'ttl_seconds', None):
        file_path = await event.download_media()
        sender = await event.get_sender()
        name = sender.first_name if sender else "ناشناس"
        await client.send_file('me', file_path, caption=f"🔥 مدیای تایمردار از طرف: {name}")
        if os.path.exists(file_path):
            os.remove(file_path)

    sender = await event.get_sender()
    if sender and not sender.contact and not sender.bot:
        await event.reply("⚠️ سلام! شما در لیست مخاطبین من نیستید. اگر مرا نمی‌شناسید، لطفاً از ارسال پیام خودداری کنید.")

@client.on(events.MessageDeleted)
async def on_deleted(event):
    if not BOT_ACTIVE:
        return
    for msg_id in event.deleted_ids:
        if msg_id in saved_messages:
            sender_id, text = saved_messages.pop(msg_id)
            await client.send_message('me', f"🗑 پیام حذف‌شده:\n\n{text}")

# ۳. خوش‌آمدگویی و ضد لینک (فقط در گروپ‌های مجاز)
@client.on(events.ChatAction)
async def welcome_join(event):
    if not BOT_ACTIVE or not event.is_group or event.chat_id not in ALLOWED_GROUPS:
        return
    if event.user_joined or event.user_added:
        user = await event.get_user()
        if user:
            mention = f"@{user.username}" if user.username else f"[{user.first_name}](tg://user?id={user.id})"
            await event.reply(f"سلام {mention} عزیز! به گروپ ما خوش آمدید 🌹✨")

@client.on(events.NewMessage(incoming=True))
async def group_handler(event):
    if not BOT_ACTIVE or not event.is_group or event.chat_id not in ALLOWED_GROUPS or not event.raw_text:
        return
    text = event.raw_text.strip()
    sender = await event.get_sender()
    mention = f"@{sender.username}" if (sender and sender.username) else (sender.first_name if sender else "دوست عزیز")

    if text in ["سلام", "سلام علیکم", "سلام به همه"]:
        await event.reply(f"علیکم سلام {mention} عزیز! خوش آمدید 🌹")
    elif text == ".":
        await event.reply(f"سلام {mention} عزیز! به گروپ ما خوش آمدید 🌹")
    elif any(link in text.lower() for link in ["http://", "https://", "t.me/", "telegram.me/", "www.", "@"]):
        try:
            perms = await client.get_permissions(event.chat_id, event.sender_id)
            if not perms.is_admin:
                await event.delete()
        except Exception:
            pass

# ۴. عکس، شعر و پند (در گروپ‌های مجاز و پی‌وی)
@client.on(events.NewMessage(pattern=r'^(عکس\s+(.+)|شعر|پند)$'))
async def fun_handler(event):
    if not BOT_ACTIVE:
        return
    if event.is_group and event.chat_id not in ALLOWED_GROUPS:
        return
    cmd = event.raw_text.strip()
    if cmd.startswith("عکس "):
        q = cmd[4:].strip()
        try:
            url = "https://wikimedia.org+" + urllib.parse.quote(q) + "&gsrnamespace=6&gsrlimit=5&prop=imageinfo&iiprop=url&format=json"
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            data = json.loads(urllib.request.urlopen(req, timeout=8).read().decode())
            pages = data.get("query", {}).get("pages", {})
            imgs = [p["imageinfo"][0]["url"] for p in pages.values() if "imageinfo" in p]
            if imgs:
                await client.send_file(event.chat_id, random.choice(imgs), caption=f"🖼 {q}", reply_to=event.id)
            else:
                await event.reply("❌ عکسی پیدا نشد.")
        except Exception:
            await event.reply("❌ خطا در دریافت عکس.")
    elif cmd in ["شعر", "پند"]:
        await event.reply(random.choice(POEMS_AND_ADVICE))

# ۵. دستورات مدیریتی سلف‌بات
@client.on(events.NewMessage(outgoing=True, pattern=r'^\.بن$'))
async def ban_user(event):
    if BOT_ACTIVE and event.is_group and event.is_reply:
        r = await event.get_reply_message()
        await client(EditBannedRequest(event.chat_id, r.sender_id, BANNED_RIGHTS))
        await event.edit("⛔️ کاربر بن شد.")

@client.on(events.NewMessage(outgoing=True, pattern=r'^\.حذف بن$'))
async def unban_user(event):
    if BOT_ACTIVE and event.is_group and event.is_reply:
        r = await event.get_reply_message()
        await client(EditBannedRequest(event.chat_id, r.sender_id, UNBAN_RIGHTS))
        await event.edit("✅ بن کاربر برداشته شد.")

@client.on(events.NewMessage(outgoing=True, pattern=r'^\.سکوت$'))
async def mute_user(event):
    if BOT_ACTIVE and event.is_group and event.is_reply:
        r = await event.get_reply_message()
        await client(EditBannedRequest(event.chat_id, r.sender_id, MUTED_RIGHTS))
        await event.edit("🔇 کاربر سکوت شد.")

@client.on(events.NewMessage(outgoing=True, pattern=r'^\.حذف سکوت$'))
async def unmute_user(event):
    if BOT_ACTIVE and event.is_group and event.is_reply:
        r = await event.get_reply_message()
        await client(EditBannedRequest(event.chat_id, r.sender_id, UNMUTE_RIGHTS))
        await event.edit("🔊 سکوت کاربر باز شد.")

@client.on(events.NewMessage(outgoing=True, pattern=r'^\.قفل گروپ$'))
async def lock_group(event):
    if BOT_ACTIVE and event.is_group:
        await client(EditChatDefaultBannedRightsRequest(event.chat_id, LOCK_GROUP_RIGHTS))
        await event.edit("🔒 گروپ قفل شد.")

@client.on(events.NewMessage(outgoing=True, pattern=r'^\.باز کردن گروپ$'))
async def unlock_group(event):
    if BOT_ACTIVE and event.is_group:
        await client(EditChatDefaultBannedRightsRequest(event.chat_id, UNLOCK_GROUP_RIGHTS))
        await event.edit("🔓 گروپ باز شد.")

@client.on(events.NewMessage(outgoing=True, pattern=r'^\.اطلاعات$'))
async def user_info(event):
    if BOT_ACTIVE and event.is_reply:
        r = await event.get_reply_message()
        u = await r.get_sender()
        if u:
            await event.edit(f"👤 نام: {u.first_name or '-'}\n🆔 آیدی: `{u.id}`\n🔗 یوزرنیم: @{u.username if u.username else '-'}")

@client.on(events.NewMessage(outgoing=True, pattern=r'^\.تکرار (\d+) (.+)$'))
async def repeat_msg(event):
    if not BOT_ACTIVE:
        return
    c = int(event.pattern_match.group(1))
    t = event.pattern_match.group(2)
    if c <= 20:
        await event.delete()
        for _ in range(c):
            await client.send_message(event.chat_id, t)
            await asyncio.sleep(0.8)

async def main():
    await client.start()
    print("✅ ربات با موفقیت روشن شد!")
    await client.run_until_disconnected()

if __name__ == '__main__':
    client.loop.run_until_complete(main())
