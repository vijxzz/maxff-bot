import os
import re
import time
import html
import threading
from http.server import HTTPServer, BaseHTTPRequestHandler
from datetime import datetime, timedelta
import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton

BOT_TOKEN = os.environ.get("BOT_TOKEN", "").strip()
ADMIN_ID_RAW = os.environ.get("ADMIN_ID", "0").strip()
ADMIN_ID = int(ADMIN_ID_RAW) if ADMIN_ID_RAW.isdigit() else 0
MINI_APP_LINK = "https://t.me/maxfflikes_bot/store"
# Replace with a direct image URL (ending in .jpg / .png / .webp) if using `/sendlog img`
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
        return


def run_web():
    port = int(os.environ.get("PORT", 10000))
    server = HTTPServer(("0.0.0.0", port), HealthHandler)
    server.serve_forever()


# --- Persistent User Tracking & State ---
def load_users() -> set[int]:
    try:
        with open(USERS_FILE, "r", encoding="utf-8") as f:
            return {int(line.strip()) for line in f if line.strip().isdigit()}
    except FileNotFoundError:
        return set()


KNOWN_USERS: set[int] = load_users()
USERS_LOCK = threading.Lock()
PENDING_STATES: dict[int, dict] = {}
STATE_LOCK = threading.Lock()


def save_user(user_id: int) -> None:
    with USERS_LOCK:
        if user_id not in KNOWN_USERS:
            KNOWN_USERS.add(user_id)
            with open(USERS_FILE, "a", encoding="utf-8") as f:
                f.write(f"{user_id}\n")


def format_log_html(raw_text: str) -> str:
    """Format text cleanly with proper spacing and bold support for both <b>...</b> and **...**."""
    if not raw_text:
        return ""

    text = html.unescape(raw_text).strip()
    text = re.sub(r"</\s*\n\s*b\s*>", "</b>", text, flags=re.IGNORECASE)
    text = re.sub(r"</\s*\n\s*code\s*>", "</code>", text, flags=re.IGNORECASE)
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text, flags=re.DOTALL)

    if re.search(r"</?(b|code|i|u|s)\b", text, flags=re.IGNORECASE):
        open_b = len(re.findall(r"<b>", text, flags=re.IGNORECASE))
        close_b = len(re.findall(r"</b>", text, flags=re.IGNORECASE))
        if open_b > close_b:
            text += "</b>" * (open_b - close_b)

        open_c = len(re.findall(r"<code>", text, flags=re.IGNORECASE))
        close_c = len(re.findall(r"</code>", text, flags=re.IGNORECASE))
        if open_c > close_c:
            text += "</code>" * (open_c - close_c)
        return text

    lines = text.splitlines()
    formatted = []
    prev_blank = False

    for idx, line in enumerate(lines):
        stripped = line.strip()
        if not stripped:
            if not prev_blank and formatted:
                formatted.append("")
                prev_blank = True
            continue

        prev_blank = False

        if set(stripped) <= {"━", "─", "-", "=", "_"}:
            formatted.append(stripped)
        elif idx == 0:
            formatted.append(f"<b>{stripped}</b>")
        elif ":" in stripped and not stripped.startswith("http"):
            key, val = stripped.split(":", 1)
            key_clean = key.strip()
            val_clean = val.strip()
            if val_clean:
                formatted.append(f"<b>{key_clean}:</b> <b>{val_clean}</b>")
            else:
                formatted.append(f"<b>{key_clean}:</b>")
        else:
            formatted.append(f"<b>{stripped}</b>")

    return "\n".join(formatted).strip()


def to_plain_fallback(formatted_html: str) -> str:
    no_tags = re.sub(r"</?(b|code|i|u|s)\b[^>]*>", "", formatted_html, flags=re.IGNORECASE)
    return html.unescape(no_tags)


def get_broadcast_targets(fallback_chat_id: int) -> set[int]:
    with USERS_LOCK:
        targets = set(KNOWN_USERS)
    return targets if targets else {fallback_chat_id}


def dispatch_sendlog(admin_chat_id: int, raw_text: str, use_banner: bool, custom_photo: str | None) -> None:
    formatted_html = format_log_html(raw_text) if raw_text else None
    plain_text = to_plain_fallback(formatted_html) if formatted_html else None
    targets = get_broadcast_targets(admin_chat_id)

    sent_count = 0
    photo_errors = 0

    for user_id in targets:
        try:
            if custom_photo:
                try:
                    bot.send_photo(user_id, photo=custom_photo, caption=formatted_html, parse_mode="HTML")
                except Exception:
                    bot.send_photo(user_id, photo=custom_photo, caption=plain_text)
                sent_count += 1
            elif use_banner:
                try:
                    bot.send_photo(user_id, photo=BANNER_IMAGE_URL, caption=formatted_html, parse_mode="HTML")
                    sent_count += 1
                except Exception:
                    photo_errors += 1
                    try:
                        bot.send_message(user_id, text=formatted_html or "", parse_mode="HTML")
                    except Exception:
                        bot.send_message(user_id, text=plain_text or "")
                    sent_count += 1
            else:
                try:
                    bot.send_message(user_id, text=formatted_html or "", parse_mode="HTML")
                except Exception:
                    bot.send_message(user_id, text=plain_text or "")
                sent_count += 1

            time.sleep(0.5)
        except Exception as e:
            print(f"Failed to send /sendlog to {user_id}: {e}")

    reply = f"✅ Sent to {sent_count} user(s)."
    if use_banner and photo_errors:
        reply += "\n⚠️ Banner image could not be fetched—reply to an uploaded photo or set a direct image URL in BANNER_IMAGE_URL."
    bot.send_message(admin_chat_id, reply)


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


# 2. CANCEL COMMAND
@bot.message_handler(commands=["cancel"])
def cancel_action(message):
    if ADMIN_ID and message.from_user.id != ADMIN_ID:
        return

    with STATE_LOCK:
        had_state = PENDING_STATES.pop(message.from_user.id, None) is not None

    if had_state:
        bot.reply_to(message, "🛑 Cancelled.")
    else:
        bot.reply_to(message, "ℹ️ Nothing to cancel.")


# 3. SENDLOG COMMAND (/sendlog or /sendlog img)
@bot.message_handler(commands=["sendlog"])
def handle_sendlog(message):
    if ADMIN_ID and message.from_user.id != ADMIN_ID:
        return

    first_line = message.text.splitlines()[0]
    args = " ".join(first_line.split()[1:]).strip().lower()
    use_banner = args in {"img", "photo", "banner"}

    if message.reply_to_message:
        src = message.reply_to_message
        raw_payload = src.text or src.caption or ""
        custom_photo = src.photo[-1].file_id if src.photo else None
        if not raw_payload and not custom_photo:
            bot.reply_to(message, "⚠️ Replied message is empty. Send /cancel to exit.")
            return
        dispatch_sendlog(message.chat.id, raw_payload, use_banner, custom_photo)
        return

    if "\n" in message.text:
        inline_text = message.text.split("\n", 1)[1].strip()
        if inline_text:
            dispatch_sendlog(message.chat.id, inline_text, use_banner, None)
            return

    with STATE_LOCK:
        PENDING_STATES[message.from_user.id] = {
            "mode": "sendlog",
            "use_banner": use_banner,
        }

    mode_label = "with image" if use_banner else "text only"
    bot.reply_to(
        message,
        f"✍️ Send your text or photo now (<b>{mode_label}</b>), or send <code>/cancel</code>."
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


# 5. PENDING INPUT HANDLER FOR /sendlog
@bot.message_handler(content_types=["text", "photo"], func=lambda m: True)
def handle_pending_input(message):
    if message.text and message.text.startswith("/"):
        return

    with STATE_LOCK:
        state = PENDING_STATES.pop(message.from_user.id, None)

    if not state or state.get("mode") != "sendlog":
        return

    raw_text = message.text or message.caption or ""
    custom_photo = message.photo[-1].file_id if message.photo else None
    use_banner = bool(state.get("use_banner"))

    if not raw_text and not custom_photo:
        bot.reply_to(message, "⚠️ Empty input. Cancelled.")
        return

    dispatch_sendlog(message.chat.id, raw_text, use_banner, custom_photo)


if __name__ == "__main__":
    threading.Thread(target=run_web, daemon=True).start()
    print("MAX FF LIKES Bot is running...")
    bot.remove_webhook()
    bot.infinity_polling(skip_pending=True, timeout=20, long_polling_timeout=15)
