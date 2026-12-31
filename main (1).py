import asyncio
import os
from config import API_ID, API_HASH
from telethon import TelegramClient, events

client = TelegramClient('session_account2', API_ID, API_HASH)

# ۱. تست آنلاین بودن (حتی در پیام‌های ذخیره‌شده کار می‌کند)
@client.on(events.NewMessage(pattern=r'^\.بیدار$'))
async def check_alive(event):
    if event.out:
        await event.edit("✅ سلف‌بات آنلاین و آماده به کار است!")

# ۲. منشی خودکار (پاسخ به کلمه سلام در پی‌وی)
@client.on(events.NewMessage(incoming=True, func=lambda e: e.is_private))
async def auto_reply(event):
    if event.raw_text.strip() == 'سلام':
        await event.reply("سلام! پیام شما دریافت شد، در اولین فرصت پاسخ می‌دهم.")

# ۳. ذخیره عکس و ویدیوی تایمردار در پی‌وی
@client.on(events.NewMessage(incoming=True, func=lambda e: e.is_private))
async def save_self_destruct(event):
    if event.media and getattr(event.media, 'ttl_seconds', None):
        file_path = await event.download_media()
        sender = await event.get_sender()
        caption = f"📸 رسانه تایمردار ذخیره شد از: {sender.first_name}"
        await client.send_file('me', file_path, caption=caption)
        if os.path.exists(file_path):
            os.remove(file_path)

# ۴. نگهبان ضد لینک در گروه‌ها و کانال‌ها
@client.on(events.NewMessage)
async def guard_bot(event):
    if event.out:
        return
    text = event.raw_text.lower()
    if 'http://' in text or 'https://' in text or 't.me/' in text:
        try:
            await event.delete()
            print("یک لینک مزاحم حذف شد!")
        except Exception:
            pass

async def main():
    await client.start()
    print("سلف‌بات اصلاح‌شده روشن شد!")
    await client.run_until_disconnected()

asyncio.run(main())