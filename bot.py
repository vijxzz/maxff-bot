import os
import time
import threading
from http.server import HTTPServer, BaseHTTPRequestHandler
from datetime import datetime, timedelta
import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton

BOT_TOKEN = os.environ.get("BOT_TOKEN", "").strip()
ADMIN_ID_RAW = os.environ.get("ADMIN_ID", "0").strip()
ADMIN_ID = int(ADMIN_ID_RAW) if ADMIN_ID_RAW.isdigit() else 0
MINI_APP_LINK = "https://t.me/maxfflikes_bot/store"
USERS_FILE = "known_users.txt"

if not BOT_TOKEN:
    raise RuntimeError("BOT_TOKEN environment variable is missing or empty.")

bot = telebot.TeleBot(BOT_TOKEN, parse_mode="HTML")


# --- Keep-Alive Web Server for Render ---
class HealthHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"MAX FF LIKES Bot is Alive!")

    def log_message(self, format, *args):
        # Suppress noisy per-request HTTP health check logs
        return


def run_web():
    port = int(os.environ.get("PORT", 10000))
    server = HTTPServer(("0.0.0.0", port), HealthHandler)
    server.serve_forever()


# --- Persistent User Tracking Functions ---
def load_users() -> set[int]:
    try:
        with open(USERS_FILE, "r", encoding="utf-8") as f:
            return {int(line.strip()) for line in f if line.strip().isdigit()}
    except FileNotFoundError:
        return set()


KNOWN_USERS: set[int] = load_users()
USERS_LOCK = threading.Lock()


def save_user(user_id: int) -> None:
    with USERS_LOCK:
        if user_id not in KNOWN_USERS:
            KNOWN_USERS.add(user_id)
            with open(USERS_FILE, "a", encoding="utf-8") as f:
                f.write(f"{user_id}\n")


# 1. START COMMAND
@bot.message_handler(commands=["start"])
def send_welcome(message):
    save_user(message.chat.id)
    markup = InlineKeyboardMarkup()
    markup.add(
        InlineKeyboardButton(
            text="🛒 Open MAX FF LIKES Store",
            url=MINI_APP_LINK
        )
    )
    bot.reply_to(
        message,
        "❤️‍🔥 <b>Welcome to MAX FF LIKES!</b>\n\n"
        "💫 <b>Speed:</b> 220 Likes / Day\n"
        "🌍 <b>Regions:</b> 15 Global Servers\n"
        "⚡️ <b>Fast & Reliable Service</b>\n\n"
        "🔥 <b>DEMO AVAILABLE — ₹20 ONLY!</b> 🔥\n"
        "⚜️ <b>Quick Trial Access</b>\n\n"
        "Tap the button below to choose your package:",
        reply_markup=markup
    )


# 2. DAILY LOGS BROADCAST COMMAND (/dailylogs maxlikes)
@bot.message_handler(commands=["dailylogs"])
def send_daily_image_logs(message):
    if ADMIN_ID and message.from_user.id != ADMIN_ID:
        return

    parts = message.text.split()
    if len(parts) < 2 or parts[1] != "maxlikes":
        return

    # Ensure this is a direct image URL supported by Telegram sendPhoto
    image_url = "https://yourimageshare.com/ib/EI2sRAHKKk"

    daily_reports = [
        (
            "⚜️<b>DAILY AUTOLIKE STARTED</b>\n"
            "━━━━━━━━━━━━━━━━━━━━━\n\n"
            "📉 Total Active UIDs: 3\n"
            "📍 Time: 09:50 AM IST"
        ),
        (
            "✅ <b>AUTOLIKE SUCCESSFUL</b>\n"
            "➖➖➖➖➖➖➖➖ ”\n\n"
            "😎 <b>Player:</b> ᴇᴡㅤᴍɪɴᴀᴛᴏ\n"
            "✅ <b>UID:</b> <code>9654653324</code>\n"
            "🌏 <b>Region:</b> ind\n"
            "📉 <b>Before:</b> 11082\n"
            "📈 <b>After:</b> 11282\n"
            "❤️‍🔥 <b>Likes Given:</b> 200\n"
            "📉 <b>Total Likes:</b> 200\n\n"
            "➖➖➖➖➖➖➖➖\n"
            "⌛ <b>Progress:</b> 9/9"
        ),
        (
            "✅ <b>AUTOLIKE SUCCESSFUL</b>\n"
            "➖➖➖➖➖➖➖➖ ”\n\n"
            "😎 <b>Player:</b> Ｍｒㅤᴘʀᴇᴍㅤ☂\n"
            "✅ <b>UID:</b> <code>1209815772</code>\n"
            "🌏 <b>Region:</b> ind\n"
            "📉 <b>Before:</b> 32589\n"
            "📈 <b>After:</b> 32809\n"
            "❤️‍🔥 <b>Likes Given:</b> 220\n"
            "📊 <b>Total Likes:</b> 10979\n\n"
            "➖➖➖➖➖➖➖➖\n"
            "⏸ <b>Progress:</b> 6/7"
        ),
        (
            "✅ <b>AUTOLIKE SUCCESSFUL</b>\n"
            "➖➖➖➖➖➖➖➖ ”\n\n"
            "😀 <b>Player:</b> ᭄✮Ãshok꧁༒☬\n"
            "✔️ <b>UID:</b> <code>2049388234</code>\n"
            "🌏 <b>Region:</b> ind\n"
            "📉 <b>Before:</b> 18301\n"
            "📈 <b>After:</b> 18520\n"
            "❤️‍🔥 <b>Likes Given:</b> 219\n"
            "📉 <b>Total Likes:</b> 10230\n\n"
            "➖➖➖➖➖➖➖➖\n"
            "⏸ <b>Progress:</b> 8/9"
        ),
    ]

    with USERS_LOCK:
        active_users = set(KNOWN_USERS)

    if not active_users:
        active_users = {message.chat.id}

    sent_count = 0

    for user_id in active_users:
        for caption_text in daily_reports:
            try:
                bot.send_photo(
                    user_id,
                    photo=image_url,
                    caption=caption_text,
                    parse_mode="HTML"
                )
                time.sleep(0.8)
                sent_count += 1
            except Exception as e:
                print(f"Failed to send log to {user_id}: {e}")

    bot.reply_to(
        message,
        f"📢 Broadcast complete! Sent to {len(active_users)} users (Total messages: {sent_count})"
    )


# 3. APPROVE COMMAND
@bot.message_handler(commands=["approve"])
def approve_order(message):
    if message.from_user.id != ADMIN_ID:
        return

    parts = message.text.strip().split()
    if len(parts) != 4:
        bot.reply_to(
            message,
            "⚠️ <b>Invalid Format!</b>\nUse:\n<code>/approve USER_ID DAYS ORDER_ID</code>"
        )
        return

    _, user_id_str, days_str, order_id = parts
    order_id = order_id.replace("#", "").upper()

    try:
        buyer_id = int(user_id_str)
        days = int(days_str)
    except ValueError:
        bot.reply_to(message, "❌ <b>USER_ID</b> and <b>DAYS</b> must be numbers.")
        return

    if days <= 0:
        bot.reply_to(message, "❌ <b>DAYS</b> must be greater than 0.")
        return

    total_likes = days * 220
    start_date = (datetime.now() + timedelta(days=1)).strftime("%d/%m/%Y")
    activation_url = f"{MINI_APP_LINK}?startapp={order_id}"

    buyer_markup = InlineKeyboardMarkup()
    buyer_markup.add(
        InlineKeyboardButton(
            text="✅ View Active Plan in Store",
            url=activation_url
        )
    )

    try:
        bot.send_message(
            buyer_id,
            f"🎉 <b>PAYMENT SUCCESSFUL!</b>\n\n"
            f"🧾 <b>Order ID:</b> <code>#{order_id}</code>\n"
            f"📦 <b>Package:</b> {days} Days ({total_likes:,} Likes)\n"
            f"⚡ <b>Daily Speed:</b> 220 Likes / Day\n"
            f"📅 <b>Starts On:</b> {start_date} (Next Day)\n"
            f"📊 <b>Status:</b> ✅ <b>SUCCESSFUL</b>\n\n"
            f"👇 <i>Tap the button below to activate your plan inside the Mini App:</i>",
            reply_markup=buyer_markup
        )

        bot.reply_to(
            message,
            f"✅ <b>Order #{order_id} Approved!</b>\n"
            f"👤 <b>Buyer ID:</b> <code>{buyer_id}</code>\n"
            f"📦 <b>Duration:</b> {days} Days (Starts {start_date})\n"
            f"📩 Confirmation receipt & activation link sent to buyer."
        )

    except Exception:
        bot.reply_to(
            message,
            f"⚠️ <b>Could not DM Buyer ({buyer_id}) directly</b> (they haven't pressed /start in @maxfflikes_bot yet).\n\n"
            f"Send this activation link to them manually in DM:\n"
            f"<code>{activation_url}</code>"
        )


if __name__ == "__main__":
    threading.Thread(target=run_web, daemon=True).start()
    print("MAX FF LIKES Bot is running...")
    bot.remove_webhook()
    bot.infinity_polling(skip_pending=True, timeout=20, long_polling_timeout=15)
