import os
import re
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
BANNER_IMAGE_URL = "https://yourimageshare.com/ib/EI2sRAHKKk"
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


def auto_bold_html(raw_text: str) -> str:
    """Wrap plain-text lines/labels in HTML <b> tags if no HTML tags are present."""
    if not raw_text:
        return ""
    # If text already has HTML formatting tags, preserve it as-is
    if re.search(r"</?(b|strong|i|em|u|ins|s|strike|del|code|pre)\b", raw_text, re.IGNORECASE):
        return raw_text

    lines = raw_text.splitlines()
    formatted = []
    for idx, line in enumerate(lines):
        stripped = line.strip()
        if not stripped:
            formatted.append("")
        elif idx == 0:
            formatted.append(f"<b>{stripped}</b>")
        elif ":" in stripped and not stripped.startswith("http"):
            key, val = stripped.split(":", 1)
            formatted.append(f"<b>{key.strip()}:</b>{val}")
        else:
            formatted.append(stripped)
    return "\n".join(formatted)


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


# 2. FLEXIBLE LOG BROADCAST COMMAND (/sendlog or /sendlog img)
@bot.message_handler(commands=["sendlog"])
def handle_sendlog(message):
    if ADMIN_ID and message.from_user.id != ADMIN_ID:
        return

    with USERS_LOCK:
        active_users = set(KNOWN_USERS)

    if not active_users:
        active_users = {message.chat.id}

    args = message.text.split(maxsplit=1)[1].strip() if len(message.text.split(maxsplit=1)) > 1 else ""
    use_banner = args.lower() in {"img", "photo", "banner"}

    if message.reply_to_message:
        source = message.reply_to_message
        raw_payload = source.html_text or source.html_caption or ""
        custom_photo = source.photo[-1].file_id if source.photo else None
    else:
        raw_parts = message.text.split("\n", 1)
        raw_payload = raw_parts[1].strip() if len(raw_parts) > 1 else ""
        custom_photo = None

    if not raw_payload and not custom_photo:
        bot.reply_to(
            message,
            "⚠️ <b>Nothing to send.</b>\n"
            "Paste text after <code>/sendlog</code> on a new line, or reply to a message/photo with <code>/sendlog</code> or <code>/sendlog img</code>."
        )
        return

    payload_html = auto_bold_html(raw_payload) if raw_payload else None

    sent_count = 0
    for user_id in active_users:
        try:
            if custom_photo:
                bot.send_photo(
                    user_id,
                    photo=custom_photo,
                    caption=payload_html,
                    parse_mode="HTML"
                )
            elif use_banner:
                bot.send_photo(
                    user_id,
                    photo=BANNER_IMAGE_URL,
                    caption=payload_html,
                    parse_mode="HTML"
                )
            else:
                bot.send_message(
                    user_id,
                    text=payload_html,
                    parse_mode="HTML"
                )
            sent_count += 1
            time.sleep(0.5)
        except Exception as e:
            print(f"Failed to send /sendlog to {user_id}: {e}")

    bot.reply_to(message, f"✅ Broadcast sent to {sent_count} user(s).")


# 3. DAILY LOGS BROADCAST COMMAND (/dailylogs maxlikes)
@bot.message_handler(commands=["dailylogs"])
def send_daily_image_logs(message):
    if ADMIN_ID and message.from_user.id != ADMIN_ID:
        return

    parts = message.text.split()
    if len(parts) < 2 or parts[1] != "maxlikes":
        return

    started_text = (
        "⚜️ <b>DAILY LIKES STARTED</b>\n"
        "━━━━━━━━━━━━━━━━━━━━━\n\n"
        "📉 <b>Total Active UIDs:</b> 2\n"
        "📍 <b>Time:</b> 11:23 AM IST"
    )

    player_cards = [
        (
            "⚡ <b>AUTOLIKE DELIVERED</b> ✅\n\n"
            "👤 <b>Player:</b> Maxx!!ﾠ\n"
            "🆔 <b>UID:</b> <code>4146103764</code>\n"
            "🌍 <b>Region:</b> <b>IND</b>\n\n"
            "📉 <b>Before:</b> <b>2,719</b> ❄️\n"
            "➕ <b>Given:</b> <b>218</b> 🧩\n"
            "📈 <b>After:</b> <b>2,937</b> 🍁\n\n"
            "⏳ <b>Days Left:</b> <b>11</b> 📆\n"
            "📅 <b>Expiry:</b> <b>05-12-2026</b> 🗓️\n\n"
            "💝 <b>Thank you for choosing us!</b>"
        ),
        (
            "⚡ <b>MANUAL LIKE DELIVERED</b> ✅\n\n"
            "👤 <b>Player:</b> MGTHALA⁷⁵\n"
            "🆔 <b>UID:</b> <code>920272715</code>\n"
            "🌍 <b>Region:</b> <b>IND</b>\n\n"
            "📉 <b>Before:</b> <b>15,971</b> ❄️\n"
            "➕ <b>Given:</b> <b>219</b> 🧩\n"
            "📈 <b>After:</b> <b>16,190</b> 🍁\n\n"
            "💝 <b>Thank you for choosing us!</b>"
        ),
    ]

    with USERS_LOCK:
        active_users = set(KNOWN_USERS)

    if not active_users:
        active_users = {message.chat.id}

    sent_count = 0

    for user_id in active_users:
        # 1st: Text-only start banner (no photo)
        try:
            bot.send_message(
                user_id,
                text=started_text,
                parse_mode="HTML"
            )
            time.sleep(0.6)
            sent_count += 1
        except Exception as e:
            print(f"Failed to send start banner to {user_id}: {e}")

        # 2nd, 3rd...: Photo cards in exact order
        for caption_text in player_cards:
            try:
                bot.send_photo(
                    user_id,
                    photo=BANNER_IMAGE_URL,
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


# 4. APPROVE COMMAND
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
