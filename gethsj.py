import telebot
import time
import json
import math

# ================= CONFIG =================

TOKEN = "8484667970:AAEOeiv8tDHbc_Ynf71k7tXXZha6wFNbzyo"
ADMIN_IDS = [8204747167]

TOTAL_TASKS = 10
COOLDOWN = 0
RESET_TIME = 2 * 60 * 60  # 2 HOURS

REDEEM_CODE = "FREE-REDEEM-2025"

TASK_CODES = [
    "TASK1A9","TASK2B8","TASK3C7","TASK4D6","TASK5E5",
    "TASK6F4","TASK7G3","TASK8H2","TASK9I1","TASK10J0"
]

SHORT_LINKS = [
    "https://vplink.in/sciiw","https://vplink.in/WwwbWd","https://vplink.in/9XOr",
    "https://vplink.in/xGgd4k","https://vplink.in/L8K76w","https://vplink.in/DT4ci",
    "https://vplink.in/NWSGz","https://vplink.in/VsTBK","https://vplink.in/grJvnc",
    "https://vplink.in/fZQIwx"
]

USERS_FILE = "users.json"

bot = telebot.TeleBot(TOKEN)
users = {}

# ================= DATA PERSISTENCE =================

def load_users():
    global users
    try:
        with open(USERS_FILE, 'r') as f:
            users_data = json.load(f)
            # Convert keys back to int if they were stored as strings
            users = {int(k): v for k, v in users_data.items()}
    except FileNotFoundError:
        users = {}
    except json.JSONDecodeError:
        print("Error decoding users.json. Starting with empty user list.")
        users = {}

def save_users():
    # Convert keys to string for JSON serialization
    users_to_save = {str(k): v for k, v in users.items()}
    with open(USERS_FILE, 'w') as f:
        json.dump(users_to_save, f, indent=4)

# Load users at the start
load_users()

# ================= HELPERS =================

def is_admin(uid):
    return uid in ADMIN_IDS

def get_user_data(uid):
    if uid not in users:
        users[uid] = {
            "task": 0,
            "last_time": 0,
            "completed": False,
            "reward": None,
            "awaiting_upi": False,
            "reset_time": time.time(),
            "referrer_id": None, # New field for Referral System
            "referrals_count": 0, # New field for Referral System
            "is_banned": False # New field for Admin Commands
        }
        save_users()
    return users[uid]

def reset_check(uid):
    user = get_user_data(uid)
    if time.time() - user["reset_time"] >= RESET_TIME:
        user.update({
            "task": 0,
            "completed": False,
            "reward": None,
            "awaiting_upi": False,
            "reset_time": time.time()
        })
        save_users()

def get_reset_time_remaining(uid):
    user = get_user_data(uid)
    time_passed = time.time() - user["reset_time"]
    remaining = RESET_TIME - time_passed
    return max(0, remaining)

def format_time(seconds):
    if seconds <= 0:
        return "0 seconds"
    
    hours = math.floor(seconds / 3600)
    minutes = math.floor((seconds % 3600) / 60)
    secs = math.floor(seconds % 60)
    
    parts = []
    if hours > 0:
        parts.append(f"{hours} hour{'s' if hours > 1 else ''}")
    if minutes > 0:
        parts.append(f"{minutes} minute{'s' if minutes > 1 else ''}")
    if secs > 0:
        parts.append(f"{secs} second{'s' if secs > 1 else ''}")
        
    return ", ".join(parts)

# ================= START =================

@bot.message_handler(commands=["start"])
def start(message):
    uid = message.chat.id
    args = message.text.split()
    
    # Initialize user data (handles new users and loads existing)
    user = get_user_data(uid)
    
    # Check for ban
    if user["is_banned"]:
        bot.send_message(uid, "❌ **You are banned from using this bot.**", parse_mode="Markdown")
        return

    # Referral logic (Phase 5)
    # Check for deep-linking parameters first
    if len(args) > 1:
        param = args[1]
        
        # 1. Referral logic
        if param.startswith("ref_"):
            referrer_id = int(param.split("_")[1])
            if referrer_id != uid and user["referrer_id"] is None:
                user["referrer_id"] = referrer_id
                # Increment referrer's count
                referrer = get_user_data(referrer_id)
                referrer["referrals_count"] += 1
                save_users()
                bot.send_message(uid, f"🎉 **Welcome!** You were referred by user `{referrer_id}`.", parse_mode="Markdown")
            
        # 2. Verification code logic (Deep-Linking)
        elif param.startswith("code_") or param.strip().upper() in [c.upper() for c in TASK_CODES]:
            code_to_verify = param.split("_")[1] if param.startswith("code_") else param
            verify_code(uid, code_to_verify)
            # If verification is successful, the flow stops here.
            return
    
    reset_check(uid)

    # Standard welcome message
    bot.send_message(
        uid,
        "🎉 **WELCOME TO FREE REWARD BOT** 🎉\n\n"
        "🧩 10 tasks complete karo\n"
        "🎁 Redeem Code ya 💰 UPI Cash pao\n\n"
        "✅ **Aapka Current Status:**",
        parse_mode="Markdown"
    )

    # Show dynamic status and next task (replaces static reset time)
    status_command(message)
    send_task(uid) # Send the task again in case status_command didn't send it (e.g., if completed)

# ================= STATUS (Phase 2) =================

@bot.message_handler(commands=["status"])
def status_command(message):
    uid = message.chat.id
    user = get_user_data(uid)
    reset_check(uid)
    
    if user["is_banned"]:
        bot.send_message(uid, "❌ **You are banned from using this bot.**", parse_mode="Markdown")
        return

    if user["completed"]:
        remaining_time = get_reset_time_remaining(uid)
        time_str = format_time(remaining_time)
        
        text = (
            "✅ **STATUS: Completed!**\n\n"
            f"🎯 **Tasks Done:** {TOTAL_TASKS}/{TOTAL_TASKS}\n"
            f"🎁 **Reward Chosen:** {user['reward'].upper() if user['reward'] else 'None'}\n\n"
            f"🔄 **Next Reset in:** {time_str}"
        )
    else:
        current_task = user["task"]
        progress_bar = "█" * current_task + "░" * (TOTAL_TASKS - current_task)
        
        text = (
            "⏳ **STATUS: In Progress**\n\n"
            f"🎯 **Tasks Done:** {current_task}/{TOTAL_TASKS}\n"
            f"Progress: `{progress_bar}`\n\n"
            f"🔗 **Next Task:** Task {current_task + 1}"
        )
        
    bot.send_message(uid, text, parse_mode="Markdown")
    
# ================= SEND TASK =================

def send_task(uid):
    user = get_user_data(uid)
    reset_check(uid)

    if user["completed"]:
        remaining_time = get_reset_time_remaining(uid)
        time_str = format_time(remaining_time)
        
        bot.send_message(
            uid,
            f"⏳ Aaj ke tasks complete ho chuke hain\n"
            f"🔄 Naye tasks **{time_str}** me milenge",
            parse_mode="Markdown"
        )
        return

    if user["task"] >= TOTAL_TASKS:
        reward_menu(uid)
        user["completed"] = True
        save_users()
        return



    t = user["task"]
    user["last_time"] = time.time()
    save_users()

    # Inline Task Buttons (Phase 3)
    markup = telebot.types.InlineKeyboardMarkup()
    markup.add(
        telebot.types.InlineKeyboardButton(
            f"🔗 Task {t+1} Link Open Karo", 
            url=SHORT_LINKS[t]
        )
    )

    bot.send_message(
        uid,
        f"✅ **Task {t+1}/{TOTAL_TASKS}**\n\n"
        f"🔗 Link open karo aur code yahan bhejo:",
        reply_markup=markup,
        parse_mode="Markdown"
    )

# ================= VERIFY =================

def verify_code(uid, code):
    user = get_user_data(uid)
    
    if user["is_banned"]:
        bot.send_message(uid, "❌ **You are banned from using this bot.**", parse_mode="Markdown")
        return

    reset_check(uid)

    if user["completed"]:
        bot.send_message(uid, "❌ Tasks already completed for this cycle.")
        return

    # Make comparison case-insensitive and strip any extra spaces
    expected_code = TASK_CODES[user["task"]].strip().upper()
    input_code = code.strip().upper()
    
    if input_code == expected_code:
        user["task"] += 1
        save_users()
        bot.send_message(uid, "✅ Task verified")
        send_task(uid)
    else:
        bot.send_message(uid, "❌ Invalid verification code. Please check again.")

# ================= REWARD MENU =================

def reward_menu(uid):
    markup = telebot.types.InlineKeyboardMarkup()
    markup.add(
        telebot.types.InlineKeyboardButton("🎁 Redeem Code", callback_data="redeem"),
        telebot.types.InlineKeyboardButton("💰 UPI Cash", callback_data="upi")
    )

    bot.send_message(
        uid,
        "🎉 **All Tasks Completed!** 🎉\n\n"
        "👇 Sirf **EK reward** choose karo:",
        reply_markup=markup,
        parse_mode="Markdown"
    )

# ================= CALLBACK =================

@bot.callback_query_handler(func=lambda call: True)
def callback(call):
    uid = call.message.chat.id
    user = get_user_data(uid)
    
    # ----- ADMIN PAYMENT DONE -----
    if call.data.startswith("done_") and is_admin(uid):
        try:
            user_id = int(call.data.split("_")[1])
            user_to_update = get_user_data(user_id)
            
            # Optional: Clear reward status after payment is done
            # user_to_update["reward"] = "paid" 
            # save_users()
            
            bot.send_message(user_id, "✅ **Payment Done 👍**", parse_mode="Markdown")
            bot.answer_callback_query(call.id, f"Payment for user {user_id} marked as done")
            bot.edit_message_reply_markup(uid, call.message.message_id, reply_markup=None)
        except Exception as e:
            bot.answer_callback_query(call.id, f"Error: {e}")
        return

    if user["reward"]:
        bot.answer_callback_query(call.id, "❌ You have already chosen a reward.")
        return

    if call.data == "redeem":
        user["reward"] = "redeem"
        save_users()
        bot.edit_message_reply_markup(uid, call.message.message_id, reply_markup=None)
        bot.send_message(uid, f"🎁 Redeem Code:\n`{REDEEM_CODE}`", parse_mode="Markdown")
        bot.answer_callback_query(call.id, "Redeem code selected.")

    elif call.data == "upi":
        user["reward"] = "upi"
        user["awaiting_upi"] = True
        save_users()
        bot.edit_message_reply_markup(uid, call.message.message_id, reply_markup=None)
        bot.send_message(
            uid,
            "💰 **UPI Payment Selected**\n\n"
            "📸 QR upload karo ya ✍️ UPI ID bhejo",
            parse_mode="Markdown"
        )
        bot.answer_callback_query(call.id, "UPI payment selected.")

# ================= UPI HANDLER =================

@bot.message_handler(content_types=["photo", "text"])
def upi_handler(message):
    uid = message.chat.id
    user = get_user_data(uid)

    if not user["awaiting_upi"]:
        # If not awaiting UPI, let the general text handler deal with it
        return

    user["awaiting_upi"] = False
    save_users()

    bot.send_message(
        uid,
        "✅ Details mil gaye hain\n"
        "💸 Payment **5–30 minutes** me mil jayega 🙏",
        parse_mode="Markdown"
    )

    # ---- ADMIN MESSAGE WITH DONE BUTTON ----
    markup = telebot.types.InlineKeyboardMarkup()
    markup.add(
        telebot.types.InlineKeyboardButton(
            "✅ PAYMENT DONE",
            callback_data=f"done_{uid}"
        )
    )

    admin_text = (
        "💰 **NEW PAYMENT REQUEST**\n\n"
        f"👤 User ID: `{uid}`\n"
        f"👤 Username: @{message.from_user.username if message.from_user.username else 'N/A'}\n"
        f"🔗 [User Profile](tg://user?id={uid})"
    )

    for admin in ADMIN_IDS:
        bot.send_message(admin, admin_text, reply_markup=markup, parse_mode="Markdown")
        if message.content_type == "photo":
            bot.send_photo(admin, message.photo[-1].file_id, caption=f"UPI QR/Details from user `{uid}`")
        else:
            bot.send_message(admin, f"UPI ID:\n`{message.text}`", parse_mode="Markdown")

# ================= ADMIN COMMANDS (Phase 4) =================

@bot.message_handler(commands=["stats", "getuser", "ban", "unban", "resetuser"])
def admin_commands(message):
    uid = message.chat.id
    if not is_admin(uid):
        return

    command = message.text.split()[0]
    args = message.text.split()[1:]
    
    if command == "/stats":
        total_users = len(users)
        active_users = sum(1 for u in users.values() if not u["completed"])
        completed_users = sum(1 for u in users.values() if u["completed"])
        banned_users = sum(1 for u in users.values() if u["is_banned"])
        
        stats_text = (
            "📊 **BOT STATISTICS**\n\n"
            f"👥 **Total Users:** {total_users}\n"
            f"🏃 **Active Users (Incomplete Cycle):** {active_users}\n"
            f"✅ **Completed Users (Current Cycle):** {completed_users}\n"
            f"🚫 **Banned Users:** {banned_users}\n"
            f"🔗 **Total Referrals:** {sum(u['referrals_count'] for u in users.values())}"
        )
        bot.send_message(uid, stats_text, parse_mode="Markdown")
        
    elif command == "/getuser":
        if not args:
            bot.send_message(uid, "Usage: `/getuser <user_id>`")
            return
        
        try:
            target_uid = int(args[0])
            target_user = users.get(target_uid)
            
            if not target_user:
                bot.send_message(uid, f"❌ User ID `{target_uid}` not found.")
                return
            
            reset_check(target_uid) # Ensure data is fresh
            
            user_info = (
                f"👤 **USER INFO: `{target_uid}`**\n"
                f"🎯 **Current Task:** {target_user['task']}/{TOTAL_TASKS}\n"
                f"✅ **Completed Cycle:** {target_user['completed']}\n"
                f"🎁 **Reward Chosen:** {target_user['reward']}\n"
                f"💰 **Awaiting UPI:** {target_user['awaiting_upi']}\n"
                f"🚫 **Banned:** {target_user['is_banned']}\n"
                f"🔗 **Referrals:** {target_user['referrals_count']}\n"
                f"⏰ **Last Reset:** {time.ctime(target_user['reset_time'])}"
            )
            bot.send_message(uid, user_info, parse_mode="Markdown")
            
        except ValueError:
            bot.send_message(uid, "❌ Invalid User ID.")
            
    elif command in ["/ban", "/unban", "/resetuser"]:
        if not args:
            bot.send_message(uid, f"Usage: `{command} <user_id>`")
            return
        
        try:
            target_uid = int(args[0])
            target_user = users.get(target_uid)
            
            if not target_user:
                bot.send_message(uid, f"❌ User ID `{target_uid}` not found.")
                return
            
            action = ""
            if command == "/ban":
                target_user["is_banned"] = True
                action = "Banned"
            elif command == "/unban":
                target_user["is_banned"] = False
                action = "Unbanned"
            elif command == "/resetuser":
                target_user.update({
                    "task": 0,
                    "completed": False,
                    "reward": None,
                    "awaiting_upi": False,
                    "reset_time": time.time()
                })
                action = "Reset"
                
            save_users()
            bot.send_message(uid, f"✅ User `{target_uid}` has been **{action}**.")
            bot.send_message(target_uid, f"🚨 Your account has been **{action}** by an admin.", parse_mode="Markdown")
            
        except ValueError:
            bot.send_message(uid, "❌ Invalid User ID.")

# ================= REFERRAL COMMAND (Phase 5) =================

@bot.message_handler(commands=["referral"])
def referral_command(message):
    uid = message.chat.id
    user = get_user_data(uid)
    
    if user["is_banned"]:
        bot.send_message(uid, "❌ **You are banned from using this bot.**", parse_mode="Markdown")
        return
        
    referral_link = f"https://t.me/{bot.get_me().username}?start=ref_{uid}"
    
    text = (
        "🔗 **YOUR REFERRAL LINK**\n\n"
        "Apne doston ko is link se invite karo aur **extra rewards** pao!\n\n"
        f"`{referral_link}`\n\n"
        f"👥 **Total Referrals:** {user['referrals_count']}"
    )
    
    bot.send_message(uid, text, parse_mode="Markdown")

# ================= RUN =================

# ================= GENERAL TEXT HANDLER =================

@bot.message_handler(content_types=["text"])
def text_handler(message):
    uid = message.chat.id
    user = get_user_data(uid)
    
    # Only process if not awaiting UPI and not a command
    if not user["awaiting_upi"] and not message.text.startswith('/'):
        verify_code(uid, message.text.strip())

# ================= RUN =================

bot.infinity_polling()
