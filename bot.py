import os
import threading
from http.server import HTTPServer, BaseHTTPRequestHandler
import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
from datetime import datetime, timedelta

# Reads token & admin ID safely from Render Environment Variables
BOT_TOKEN = os.environ.get("BOT_TOKEN")
ADMIN_ID = int(os.environ.get("ADMIN_ID", "0"))
MINI_APP_LINK = "https://t.me/maxfflikes_bot/store"

bot = telebot.TeleBot(BOT_TOKEN, parse_mode="HTML")


# --- Keep-Alive Web Server for Render ---
class HealthHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"MAX FF LIKES Bot is Alive!")

def run_web():
    port = int(os.environ.get("PORT", 10000))
    HTTPServer(("0.0.0.0", port), HealthHandler).serve_forever()
# ----------------------------------------


@bot.message_handler(commands=["start"])
def send_welcome(message):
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
        "⚡ <b>Speed:</b> 220 Likes / Day\n"
        "🌍 <b>Regions:</b> 15 Global Servers\n\n"
        "Tap the button below to choose your package:",
        reply_markup=markup
    )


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
    
    # Clears any stuck Telegram webhooks to fix 409 conflict errors
    bot.remove_webhook()
    
    bot.infinity_polling()
