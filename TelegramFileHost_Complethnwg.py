# -*- coding: utf-8 -*-
import subprocess
import sys
import os

# ✅ Auto-install missing modules
def auto_install(package):
    try:
        __import__(package)
    except ModuleNotFoundError:
        print(f"📦 Installing missing package: {package} ...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", package])
        print(f"✅ Installed: {package}")

# Auto-install required modules
for mod in ["telebot", "psutil", "requests", "flask"]:
    auto_install(mod)

# --- After auto-install, import all modules safely ---
import telebot
import zipfile
import tempfile
import shutil
from telebot import types
import time
from datetime import datetime, timedelta
import psutil
import sqlite3
import json
import logging
import signal
import threading
import re
import atexit
import requests
from flask import Flask
from threading import Thread
import platform
import subprocess as sp

app = Flask('')

@app.route('/')
def home():
    return "🤖 TELEGRAM  HOSTING BOT - ACTIVE"

def run_flask():
    port = int(os.environ.get("PORT", 8080))
    app.run(host='0.0.0.0', port=port)

def keep_alive():
    t = Thread(target=run_flask)
    t.daemon = True
    t.start()
    print("✅ Flask Keep-Alive server started.")

# --- Configuration ---
TOKEN = '8648736537:AAEuu47HgXtyd926tZdoQZC8wX_1gvYVgFM'
OWNER_ID = 7810637734
ADMIN_ID = 7810637734
YOUR_USERNAME = 'The_Dark_Mamun'
UPDATE_CHANNEL = 'https://t.me/GAJARBOTOLX'
GITHUB_REPO = 'https://github.com/THEDARKMAMUN/Python-panel-'

# Folder setup
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
UPLOAD_BOTS_DIR = os.path.join(BASE_DIR, 'upload_bots')
IROTECH_DIR = os.path.join(BASE_DIR, 'inf')
DATABASE_PATH = os.path.join(IROTECH_DIR, 'bot_data.db')
BACKUP_DIR = os.path.join(IROTECH_DIR, 'backups')

# File upload limits
FREE_USER_LIMIT = 10
SUBSCRIBED_USER_LIMIT = 15
ADMIN_LIMIT = 999
OWNER_LIMIT = float('inf')

# Create necessary directories
os.makedirs(UPLOAD_BOTS_DIR, exist_ok=True)
os.makedirs(IROTECH_DIR, exist_ok=True)
os.makedirs(BACKUP_DIR, exist_ok=True)

# Initialize bot
bot = telebot.TeleBot(TOKEN)

# --- Data structures ---
bot_scripts = {}
user_subscriptions = {}
user_files = {}
active_users = set()
admin_ids = {ADMIN_ID, OWNER_ID}
banned_users = set()
bot_locked = False
sleep_mode = False
sleep_timer = None
ai_enabled = True

# --- Logging Setup ---
logging.basicConfig(level=logging.INFO,
                    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# --- Command Button Layouts ---
USER_BUTTONS = [
    ["📢 Updates Channel", "🧠 AI Assistant"],
    ["📁 My Files", "📤 Upload File"],
    ["🐙 Github Repo", "📊 Statistics"],
    ["🏓 Ping", "⏰ Manage Sleep Mode"],
    ["🔍 Search Files", "✏ Rename File"],
    ["📋 Manual List", "📦 Manual Install"],
    ["🟢 Running Bots", "🔄 Restart File"],
    ["⚙ Settings", "📞 Contact Owner"]
]

ADMIN_BUTTONS = [
    ["📢 Updates Channel", "🧠 AI Assistant"],
    ["📁 My Files", "📤 Upload File"],
    ["🐙 Github Repo", "📊 Statistics"],
    ["🏓 Ping", "⏰ Manage Sleep Mode"],
    ["✏ Rename File", "📋 Manual List"],
    ["📦 Manual Install", "🟢 Running Bots"],
    ["🔄 Restart All Files", "⛔ Stop All Files"],
    ["📢 Broadcast", "📨 Send Notification"],
    ["🔍 Search Files", "👥 All Users List"],
    ["📂 All Files", "👥 Online Users List"],
    ["🔒 Lock Bot", "🔓 Unlock Bot"],
    ["🚫 Ban User", "✅ Unban User"],
    ["➕ Add Admin", "➖ Remove Admin"],
    ["🗑 Delete User Files", "📈 CPU Usage"],
    ["💾 RAM Usage", "💽 Disk Usage"],
    ["📜 System Logs", "📊 Active Processes"],
    ["🧹 Cleanup Storage", "📦 Backup Database"],
    ["♻ Restore Backup", "⚙ Settings"],
    ["📞 Contact Owner"]
]

FILE_MANAGER_BUTTONS = [
    ["▶ Start", "⏹ Stop"],
    ["🔄 Restart", "📜 Logs"],
    ["🗑 Delete", "📂 Open Folder"],
    ["📄 Download", "✏ Rename"],
    ["📦 Install Packages", "🧹 Clear Logs"],
    ["📊 Status"]
]

# --- Database Setup ---
def init_db():
    logger.info(f"Initializing database at: {DATABASE_PATH}")
    try:
        conn = sqlite3.connect(DATABASE_PATH, check_same_thread=False)
        c = conn.cursor()
        c.execute('''CREATE TABLE IF NOT EXISTS subscriptions
                     (user_id INTEGER PRIMARY KEY, expiry TEXT)''')
        c.execute('''CREATE TABLE IF NOT EXISTS user_files
                     (user_id INTEGER, file_name TEXT, file_path TEXT, file_type TEXT,
                      PRIMARY KEY (user_id, file_name))''')
        c.execute('''CREATE TABLE IF NOT EXISTS active_users
                     (user_id INTEGER PRIMARY KEY, username TEXT, join_date TEXT)''')
        c.execute('''CREATE TABLE IF NOT EXISTS admins
                     (user_id INTEGER PRIMARY KEY)''')
        c.execute('''CREATE TABLE IF NOT EXISTS banned_users
                     (user_id INTEGER PRIMARY KEY, ban_date TEXT, reason TEXT)''')
        c.execute('INSERT OR IGNORE INTO admins (user_id) VALUES (?)', (OWNER_ID,))
        if ADMIN_ID != OWNER_ID:
            c.execute('INSERT OR IGNORE INTO admins (user_id) VALUES (?)', (ADMIN_ID,))
        conn.commit()
        conn.close()
        logger.info("✅ Database initialized successfully.")
    except Exception as e:
        logger.error(f"❌ Database initialization error: {e}", exc_info=True)

def load_data():
    logger.info("📂 Loading data from database...")
    try:
        conn = sqlite3.connect(DATABASE_PATH, check_same_thread=False)
        c = conn.cursor()
        
        c.execute('SELECT user_id, expiry FROM subscriptions')
        for user_id, expiry in c.fetchall():
            try:
                user_subscriptions[user_id] = {'expiry': datetime.fromisoformat(expiry)}
            except ValueError:
                logger.warning(f"⚠️ Invalid expiry date for user {user_id}: {expiry}")
        
        c.execute('SELECT user_id, file_name, file_path, file_type FROM user_files')
        for user_id, file_name, file_path, file_type in c.fetchall():
            if user_id not in user_files:
                user_files[user_id] = []
            user_files[user_id].append((file_name, file_type, file_path))
        
        c.execute('SELECT user_id FROM active_users')
        active_users.update(user_id for user_id, in c.fetchall())
        
        c.execute('SELECT user_id FROM admins')
        admin_ids.update(user_id for user_id, in c.fetchall())
        
        c.execute('SELECT user_id FROM banned_users')
        banned_users.update(user_id for user_id, in c.fetchall())
        
        conn.close()
        logger.info("✅ Data loaded successfully.")
    except Exception as e:
        logger.error(f"❌ Error loading data: {e}", exc_info=True)

# --- Database Functions ---
def save_user_file(user_id, file_name, file_path, file_type):
    try:
        conn = sqlite3.connect(DATABASE_PATH, check_same_thread=False)
        c = conn.cursor()
        c.execute('''INSERT OR REPLACE INTO user_files (user_id, file_name, file_path, file_type)
                     VALUES (?, ?, ?, ?)''', (user_id, file_name, file_path, file_type))
        conn.commit()
        conn.close()
        logger.info(f"✅ File saved: {file_name} for user {user_id}")
    except Exception as e:
        logger.error(f"❌ Error saving file: {e}")

def remove_user_file(user_id, file_name):
    try:
        conn = sqlite3.connect(DATABASE_PATH, check_same_thread=False)
        c = conn.cursor()
        c.execute('DELETE FROM user_files WHERE user_id = ? AND file_name = ?', (user_id, file_name))
        conn.commit()
        conn.close()
        if user_id in user_files:
            user_files[user_id] = [(f, t, p) for f, t, p in user_files[user_id] if f != file_name]
        logger.info(f"✅ File deleted: {file_name} for user {user_id}")
        return True
    except Exception as e:
        logger.error(f"❌ Error deleting file: {e}")
        return False

def add_to_active_users(user_id, username=""):
    try:
        active_users.add(user_id)
        conn = sqlite3.connect(DATABASE_PATH, check_same_thread=False)
        c = conn.cursor()
        c.execute('INSERT OR IGNORE INTO active_users (user_id, username, join_date) VALUES (?, ?, ?)',
                  (user_id, username, datetime.now().isoformat()))
        conn.commit()
        conn.close()
    except Exception as e:
        logger.error(f"❌ Error adding active user: {e}")

def ban_user(user_id, reason=""):
    try:
        banned_users.add(user_id)
        conn = sqlite3.connect(DATABASE_PATH, check_same_thread=False)
        c = conn.cursor()
        c.execute('INSERT OR REPLACE INTO banned_users (user_id, ban_date, reason) VALUES (?, ?, ?)',
                  (user_id, datetime.now().isoformat(), reason))
        conn.commit()
        conn.close()
        logger.warning(f"🚫 User {user_id} banned. Reason: {reason}")
        return True
    except Exception as e:
        logger.error(f"❌ Error banning user: {e}")
        return False

def unban_user(user_id):
    try:
        banned_users.discard(user_id)
        conn = sqlite3.connect(DATABASE_PATH, check_same_thread=False)
        c = conn.cursor()
        c.execute('DELETE FROM banned_users WHERE user_id = ?', (user_id,))
        conn.commit()
        conn.close()
        logger.info(f"✅ User {user_id} unbanned")
        return True
    except Exception as e:
        logger.error(f"❌ Error unbanning user: {e}")
        return False

def is_user_banned(user_id):
    return user_id in banned_users

def save_subscription(user_id, expiry):
    try:
        user_subscriptions[user_id] = {'expiry': expiry}
        conn = sqlite3.connect(DATABASE_PATH, check_same_thread=False)
        c = conn.cursor()
        c.execute('INSERT OR REPLACE INTO subscriptions (user_id, expiry) VALUES (?, ?)',
                  (user_id, expiry.isoformat()))
        conn.commit()
        conn.close()
        logger.info(f"✅ Subscription saved for user {user_id}")
    except Exception as e:
        logger.error(f"❌ Error saving subscription: {e}")

def remove_subscription(user_id):
    try:
        user_subscriptions.pop(user_id, None)
        conn = sqlite3.connect(DATABASE_PATH, check_same_thread=False)
        c = conn.cursor()
        c.execute('DELETE FROM subscriptions WHERE user_id = ?', (user_id,))
        conn.commit()
        conn.close()
        logger.info(f"✅ Subscription removed for user {user_id}")
    except Exception as e:
        logger.error(f"❌ Error removing subscription: {e}")

def add_admin_db(user_id):
    try:
        admin_ids.add(user_id)
        conn = sqlite3.connect(DATABASE_PATH, check_same_thread=False)
        c = conn.cursor()
        c.execute('INSERT OR IGNORE INTO admins (user_id) VALUES (?)', (user_id,))
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        logger.error(f"❌ Error adding admin: {e}")
        return False

def remove_admin_db(user_id):
    try:
        admin_ids.discard(user_id)
        conn = sqlite3.connect(DATABASE_PATH, check_same_thread=False)
        c = conn.cursor()
        c.execute('DELETE FROM admins WHERE user_id = ?', (user_id,))
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        logger.error(f"❌ Error removing admin: {e}")
        return False

# --- Process Management Functions ---
def start_script(script_path):
    try:
        process = sp.Popen([sys.executable, script_path], 
                          stdout=sp.PIPE, stderr=sp.PIPE)
        script_name = os.path.basename(script_path)
        bot_scripts[script_name] = {
            'process': process,
            'path': script_path,
            'start_time': datetime.now(),
            'status': 'running'
        }
        logger.info(f"▶ Started: {script_name} (PID: {process.pid})")
        return True
    except Exception as e:
        logger.error(f"❌ Error starting script: {e}")
        return False

def stop_script(script_name):
    try:
        if script_name in bot_scripts:
            process = bot_scripts[script_name]['process']
            process.terminate()
            bot_scripts[script_name]['status'] = 'stopped'
            logger.info(f"⏹ Stopped: {script_name}")
            return True
        return False
    except Exception as e:
        logger.error(f"❌ Error stopping script: {e}")
        return False

def restart_script(script_name):
    try:
        if script_name in bot_scripts:
            stop_script(script_name)
            time.sleep(2)
            script_path = bot_scripts[script_name]['path']
            del bot_scripts[script_name]
            return start_script(script_path)
        return False
    except Exception as e:
        logger.error(f"❌ Error restarting script: {e}")
        return False

def get_script_logs(script_name):
    try:
        if script_name in bot_scripts:
            process = bot_scripts[script_name]['process']
            stdout, stderr = process.communicate(timeout=2)
            return (stdout + stderr).decode('utf-8', errors='ignore')
    except:
        pass
    return "📜 No logs available"

def get_script_status(script_name):
    try:
        if script_name in bot_scripts:
            script_info = bot_scripts[script_name]
            process = script_info['process']
            uptime = datetime.now() - script_info['start_time']
            status = "🟢 Running" if process.poll() is None else "🔴 Stopped"
            return f"{status}\n⏱ Uptime: {uptime}\n📍 PID: {process.pid}"
    except:
        pass
    return "📊 Status unavailable"

# --- System Information Functions ---
def get_cpu_usage():
    try:
        return f"📈 CPU Usage: {psutil.cpu_percent(interval=1)}%"
    except:
        return "📈 CPU Usage: N/A"

def get_ram_usage():
    try:
        mem = psutil.virtual_memory()
        return f"💾 RAM: {mem.percent}% ({mem.used / (1024**3):.2f}GB / {mem.total / (1024**3):.2f}GB)"
    except:
        return "💾 RAM: N/A"

def get_disk_usage():
    try:
        disk = psutil.disk_usage('/')
        return f"💽 Disk: {disk.percent}% ({disk.used / (1024**3):.2f}GB / {disk.total / (1024**3):.2f}GB)"
    except:
        return "💽 Disk: N/A"

def get_system_info():
    try:
        info = f"""
📊 SYSTEM INFORMATION
━━━━━━━━━━━━━━━━━━━━
🖥 OS: {platform.system()} {platform.release()}
🐍 Python: {sys.version.split()[0]}
💻 Processor: {platform.processor()}
🔢 CPU Cores: {psutil.cpu_count()}
{get_cpu_usage()}
{get_ram_usage()}
{get_disk_usage()}
⏰ Current Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
"""
        return info
    except Exception as e:
        return f"❌ Error getting system info: {e}"

def get_active_processes():
    try:
        processes = []
        for proc in psutil.process_iter(['pid', 'name', 'memory_percent']):
            try:
                if proc.memory_percent() > 1:
                    processes.append(f"• {proc.info['name']} (PID: {proc.info['pid']}) - {proc.info['memory_percent']:.1f}%")
            except:
                pass
        return "📊 Top Processes:\n" + "\n".join(processes[:10]) if processes else "No processes found"
    except:
        return "📊 Process info unavailable"

# --- Sleep Mode Functions ---
def enable_sleep_mode(hours=1):
    global sleep_mode, sleep_timer
    sleep_mode = True
    sleep_timer = datetime.now() + timedelta(hours=hours)
    logger.warning(f"😴 Sleep mode enabled for {hours} hour(s). Resume at: {sleep_timer}")
    return True

def disable_sleep_mode():
    global sleep_mode, sleep_timer
    sleep_mode = False
    sleep_timer = None
    logger.info("⏰ Sleep mode disabled")
    return True

def check_sleep_mode():
    global sleep_mode, sleep_timer
    if sleep_mode and sleep_timer and datetime.now() > sleep_timer:
        disable_sleep_mode()
    return sleep_mode

# --- Message Handlers ---
@bot.message_handler(commands=['start', 'help'])
def start_handler(message):
    user_id = message.from_user.id
    username = message.from_user.username or "Unknown"
    
    if is_user_banned(user_id):
        bot.reply_to(message, "🚫 You are banned from using this bot.")
        return
    
    add_to_active_users(user_id, username)
    
    welcome_text = f"""
👋 **Welcome to File Hosting Bot!**

🤖 This bot helps you host and manage files easily.

**Your Commands:**
/start - Show this help
/help - Show help
/upload - Upload a file
/myfiles - View your files
/ping - Check bot speed
/stats - View statistics
/settings - Configure settings
/contact - Contact owner

**Admin Commands:** (if you're admin)
/admin - Access admin panel
/broadcast - Send message to all users
/banuser - Ban a user
/unbanuser - Unban a user

📞 Need help? Use /contact to reach the owner!
"""
    
    if user_id in admin_ids:
        markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
        markup.add(*ADMIN_BUTTONS)
    else:
        markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
        markup.add(*USER_BUTTONS)
    
    bot.send_message(message.chat.id, welcome_text, parse_mode='Markdown', reply_markup=markup)

# --- All Button Handlers ---
@bot.message_handler(func=lambda message: message.text == "📢 Updates Channel")
def updates_channel(message):
    bot.send_message(message.chat.id, f"📢 **Join Our Updates Channel:**\n{UPDATE_CHANNEL}", 
                    parse_mode='Markdown')

@bot.message_handler(func=lambda message: message.text == "🧠 AI Assistant")
def ai_assistant(message):
    if not ai_enabled:
        bot.reply_to(message, "❌ AI Assistant is currently disabled")
        return
    bot.send_message(message.chat.id, "🧠 AI Assistant is available!\nSend any question or task.")
    bot.register_next_step_handler(message, process_ai_request)

def process_ai_request(message):
    user_query = message.text
    # Simulate AI response
    response = f"🤖 AI Response:\n\nYour question: {user_query}\n\n(AI processing enabled)"
    bot.reply_to(message, response)

@bot.message_handler(func=lambda message: message.text == "📁 My Files")
def my_files(message):
    user_id = message.from_user.id
    if user_id in user_files and user_files[user_id]:
        file_list = "\n".join([f"📄 {fname}" for fname, _, _ in user_files[user_id]])
        bot.send_message(message.chat.id, f"📁 **Your Files:**\n{file_list}", parse_mode='Markdown')
    else:
        bot.send_message(message.chat.id, "📁 You don't have any files yet.")

@bot.message_handler(func=lambda message: message.text == "📤 Upload File")
def upload_file_handler(message):
    bot.send_message(message.chat.id, "📤 Send the file you want to upload:")
    bot.register_next_step_handler(message, process_file_upload)

def process_file_upload(message):
    user_id = message.from_user.id
    if message.content_type == 'document':
        file_info = bot.get_file(message.document.file_id)
        file_name = message.document.file_name
        file_path = os.path.join(UPLOAD_BOTS_DIR, f"{user_id}_{file_name}")
        
        downloaded_file = bot.download_file(file_info.file_path)
        with open(file_path, 'wb') as f:
            f.write(downloaded_file)
        
        save_user_file(user_id, file_name, file_path, 'document')
        if user_id not in user_files:
            user_files[user_id] = []
        user_files[user_id].append((file_name, 'document', file_path))
        
        bot.send_message(message.chat.id, f"✅ File uploaded successfully!\n📄 {file_name}")
    else:
        bot.send_message(message.chat.id, "❌ Please send a file.")

@bot.message_handler(func=lambda message: message.text == "🐙 Github Repo")
def github_repo(message):
    bot.send_message(message.chat.id, f"🐙 **GitHub Repository:**\n{GITHUB_REPO}", 
                    parse_mode='Markdown')

@bot.message_handler(func=lambda message: message.text == "📊 Statistics")
def statistics(message):
    user_id = message.from_user.id
    if user_id not in admin_ids:
        user_file_count = len(user_files.get(user_id, []))
        bot.send_message(message.chat.id, f"📊 **Your Statistics:**\n📁 Files: {user_file_count}")
    else:
        total_users = len(active_users)
        total_files = sum(len(files) for files in user_files.values())
        total_scripts = len(bot_scripts)
        stats = f"""
📊 **BOT STATISTICS**
━━━━━━━━━━━━━━━━━━━━
👥 Total Users: {total_users}
📁 Total Files: {total_files}
🤖 Running Bots: {total_scripts}
🔒 Locked: {'Yes' if bot_locked else 'No'}
😴 Sleep Mode: {'Yes' if sleep_mode else 'No'}
⏰ Active Admins: {len(admin_ids)}
🚫 Banned Users: {len(banned_users)}
"""
        bot.send_message(message.chat.id, stats, parse_mode='Markdown')

@bot.message_handler(func=lambda message: message.text == "🏓 Ping")
def ping(message):
    start = time.time()
    msg = bot.send_message(message.chat.id, "🏓 Pinging...")
    elapsed = (time.time() - start) * 1000
    bot.edit_message_text(f"🏓 **Pong!**\n⚡ Response time: {elapsed:.2f}ms", 
                         message.chat.id, msg.message_id, parse_mode='Markdown')

@bot.message_handler(func=lambda message: message.text == "⏰ Manage Sleep Mode")
def manage_sleep_mode(message):
    user_id = message.from_user.id
    if user_id not in admin_ids:
        bot.send_message(message.chat.id, "❌ Admin only")
        return
    
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("😴 Enable (1h)", callback_data="sleep_1"))
    markup.add(types.InlineKeyboardButton("😴 Enable (2h)", callback_data="sleep_2"))
    markup.add(types.InlineKeyboardButton("⏰ Disable Sleep", callback_data="sleep_off"))
    bot.send_message(message.chat.id, "⏰ Select sleep duration:", reply_markup=markup)

@bot.message_handler(func=lambda message: message.text == "🔍 Search Files")
def search_files(message):
    user_id = message.from_user.id
    bot.send_message(message.chat.id, "🔍 What filename to search?")
    bot.register_next_step_handler(message, process_search_files)

def process_search_files(message):
    user_id = message.from_user.id
    search_term = message.text.lower()
    
    if user_id in admin_ids:
        results = []
        for uid, files in user_files.items():
            for fname, _, _ in files:
                if search_term in fname.lower():
                    results.append(f"👤 User {uid}: {fname}")
    else:
        results = [fname for fname, _, _ in user_files.get(user_id, []) if search_term in fname.lower()]
    
    if results:
        bot.send_message(message.chat.id, "🔍 **Search Results:**\n" + "\n".join(results))
    else:
        bot.send_message(message.chat.id, "🔍 No files found matching your search.")

@bot.message_handler(func=lambda message: message.text == "✏ Rename File")
def rename_file(message):
    user_id = message.from_user.id
    if user_id not in user_files or not user_files[user_id]:
        bot.send_message(message.chat.id, "📁 You have no files to rename.")
        return
    
    file_list = "\n".join([f"📄 {fname}" for fname, _, _ in user_files[user_id]])
    bot.send_message(message.chat.id, f"Which file to rename?\n{file_list}")
    bot.register_next_step_handler(message, process_rename_file)

def process_rename_file(message):
    user_id = message.from_user.id
    old_name = message.text
    
    if any(fname == old_name for fname, _, _ in user_files.get(user_id, [])):
        bot.send_message(message.chat.id, f"📝 New name for {old_name}?")
        bot.register_next_step_handler(message, lambda m: confirm_rename(m, user_id, old_name))
    else:
        bot.send_message(message.chat.id, "❌ File not found")

def confirm_rename(message, user_id, old_name):
    new_name = message.text
    if user_id in user_files:
        for i, (fname, ftype, fpath) in enumerate(user_files[user_id]):
            if fname == old_name:
                user_files[user_id][i] = (new_name, ftype, fpath)
                remove_user_file(user_id, old_name)
                save_user_file(user_id, new_name, fpath, ftype)
                bot.send_message(message.chat.id, f"✅ File renamed: {old_name} → {new_name}")
                return
    bot.send_message(message.chat.id, "❌ Error renaming file")

@bot.message_handler(func=lambda message: message.text == "📋 Manual List")
def manual_list(message):
    bot.send_message(message.chat.id, """
📋 **Available Commands:**

**User Commands:**
/start - Start bot
/upload - Upload file
/myfiles - View files
/ping - Test speed
/stats - Statistics
/search - Search files

**Admin Commands:**
/admin - Admin panel
/broadcast - Send to all
/banuser - Ban user
/unbanuser - Unban user
/sysinfo - System info
""", parse_mode='Markdown')

@bot.message_handler(func=lambda message: message.text == "📦 Manual Install")
def manual_install(message):
    user_id = message.from_user.id
    if user_id not in admin_ids:
        bot.send_message(message.chat.id, "❌ Admin only")
        return
    
    bot.send_message(message.chat.id, "📦 Enter Python package to install (e.g., requests):")
    bot.register_next_step_handler(message, process_package_install)

def process_package_install(message):
    package = message.text.strip()
    try:
        sp.check_call([sys.executable, "-m", "pip", "install", package])
        bot.send_message(message.chat.id, f"✅ Package '{package}' installed successfully!")
    except Exception as e:
        bot.send_message(message.chat.id, f"❌ Error installing package: {e}")

@bot.message_handler(func=lambda message: message.text == "🟢 Running Bots")
def running_bots(message):
    user_id = message.from_user.id
    if user_id not in admin_ids:
        bot.send_message(message.chat.id, "❌ Admin only")
        return
    
    if bot_scripts:
        script_list = "\n".join([f"🤖 {name}: {info['status']}" for name, info in bot_scripts.items()])
        bot.send_message(message.chat.id, f"🟢 **Running Bots:**\n{script_list}")
    else:
        bot.send_message(message.chat.id, "🔴 No running bots")

@bot.message_handler(func=lambda message: message.text == "🔄 Restart File")
def restart_file(message):
    user_id = message.from_user.id
    if user_id not in admin_ids:
        bot.send_message(message.chat.id, "❌ Admin only")
        return
    
    if bot_scripts:
        script_list = "\n".join([f"🤖 {name}" for name in bot_scripts.keys()])
        bot.send_message(message.chat.id, f"Which bot to restart?\n{script_list}")
        bot.register_next_step_handler(message, process_restart_bot)
    else:
        bot.send_message(message.chat.id, "No bots to restart")

def process_restart_bot(message):
    script_name = message.text.strip()
    if restart_script(script_name):
        bot.send_message(message.chat.id, f"✅ {script_name} restarted!")
    else:
        bot.send_message(message.chat.id, "❌ Failed to restart bot")

@bot.message_handler(func=lambda message: message.text == "⚙ Settings")
def settings(message):
    user_id = message.from_user.id
    
    settings_text = f"""
⚙ **YOUR SETTINGS**
━━━━━━━━━━━━━━━━━━━━
👤 User ID: {user_id}
🟢 Status: Active
📁 Files: {len(user_files.get(user_id, []))}
"""
    
    if user_id in admin_ids:
        settings_text += f"""
**ADMIN SETTINGS**
━━━━━━━━━━━━━━━━━━━━
🤖 Bot Locked: {'Yes' if bot_locked else 'No'}
😴 Sleep Mode: {'Yes' if sleep_mode else 'No'}
🧠 AI Enabled: {'Yes' if ai_enabled else 'No'}
👥 Total Users: {len(active_users)}
"""
    
    bot.send_message(message.chat.id, settings_text, parse_mode='Markdown')

@bot.message_handler(func=lambda message: message.text == "📞 Contact Owner")
def contact_owner(message):
    owner_text = f"""
📞 **Contact Owner**
━━━━━━━━━━━━━━━━━━━━
👤 Username: @{YOUR_USERNAME}
📢 Channel: {UPDATE_CHANNEL}
📧 Message owner for support
"""
    bot.send_message(message.chat.id, owner_text, parse_mode='Markdown')

# --- ADMIN ONLY COMMANDS ---
@bot.message_handler(func=lambda message: message.text == "👥 All Users List")
def all_users_list(message):
    user_id = message.from_user.id
    if user_id not in admin_ids:
        bot.send_message(message.chat.id, "❌ Admin only")
        return
    
    user_list = "\n".join([f"👤 {uid}" for uid in sorted(active_users)])
    if user_list:
        bot.send_message(message.chat.id, f"👥 **All Users ({len(active_users)}):**\n{user_list}")
    else:
        bot.send_message(message.chat.id, "No users yet")

@bot.message_handler(func=lambda message: message.text == "👥 Online Users List")
def online_users_list(message):
    user_id = message.from_user.id
    if user_id not in admin_ids:
        bot.send_message(message.chat.id, "❌ Admin only")
        return
    
    online_list = "\n".join([f"🟢 {uid}" for uid in sorted(active_users)])
    if online_list:
        bot.send_message(message.chat.id, f"🟢 **Online Users ({len(active_users)}):**\n{online_list}")
    else:
        bot.send_message(message.chat.id, "No online users")

@bot.message_handler(func=lambda message: message.text == "📂 All Files")
def all_files_admin(message):
    user_id = message.from_user.id
    if user_id not in admin_ids:
        bot.send_message(message.chat.id, "❌ Admin only")
        return
    
    total = sum(len(files) for files in user_files.values())
    file_list = []
    for uid, files in user_files.items():
        for fname, _, _ in files:
            file_list.append(f"👤 {uid}: 📄 {fname}")
    
    if file_list:
        bot.send_message(message.chat.id, f"📂 **All Files ({total}):**\n" + "\n".join(file_list[:50]))
    else:
        bot.send_message(message.chat.id, "No files yet")

@bot.message_handler(func=lambda message: message.text == "🚫 Ban User")
def ban_user_handler(message):
    user_id = message.from_user.id
    if user_id not in admin_ids:
        bot.send_message(message.chat.id, "❌ Admin only")
        return
    
    bot.send_message(message.chat.id, "🚫 Enter User ID to ban:")
    bot.register_next_step_handler(message, process_ban_user)

def process_ban_user(message):
    try:
        ban_id = int(message.text)
        if ban_user(ban_id, "Banned by admin"):
            bot.send_message(message.chat.id, f"✅ User {ban_id} banned!")
            try:
                bot.send_message(ban_id, "🚫 You have been banned from this bot.")
            except:
                pass
        else:
            bot.send_message(message.chat.id, "❌ Error banning user")
    except:
        bot.send_message(message.chat.id, "❌ Invalid ID")

@bot.message_handler(func=lambda message: message.text == "✅ Unban User")
def unban_user_handler(message):
    user_id = message.from_user.id
    if user_id not in admin_ids:
        bot.send_message(message.chat.id, "❌ Admin only")
        return
    
    bot.send_message(message.chat.id, "✅ Enter User ID to unban:")
    bot.register_next_step_handler(message, process_unban_user)

def process_unban_user(message):
    try:
        unban_id = int(message.text)
        if unban_user(unban_id):
            bot.send_message(message.chat.id, f"✅ User {unban_id} unbanned!")
            try:
                bot.send_message(unban_id, "✅ You have been unbanned!")
            except:
                pass
        else:
            bot.send_message(message.chat.id, "❌ Error unbanning user")
    except:
        bot.send_message(message.chat.id, "❌ Invalid ID")

@bot.message_handler(func=lambda message: message.text == "🔒 Lock Bot")
def lock_bot_handler(message):
    global bot_locked
    user_id = message.from_user.id
    if user_id != OWNER_ID:
        bot.send_message(message.chat.id, "❌ Owner only")
        return
    
    bot_locked = True
    bot.send_message(message.chat.id, "🔒 Bot locked! Only admins can use it.")
    logger.warning("Bot locked by owner")

@bot.message_handler(func=lambda message: message.text == "🔓 Unlock Bot")
def unlock_bot_handler(message):
    global bot_locked
    user_id = message.from_user.id
    if user_id != OWNER_ID:
        bot.send_message(message.chat.id, "❌ Owner only")
        return
    
    bot_locked = False
    bot.send_message(message.chat.id, "🔓 Bot unlocked!")
    logger.info("Bot unlocked by owner")

@bot.message_handler(func=lambda message: message.text == "➕ Add Admin")
def add_admin_handler(message):
    user_id = message.from_user.id
    if user_id != OWNER_ID:
        bot.send_message(message.chat.id, "❌ Owner only")
        return
    
    bot.send_message(message.chat.id, "➕ Enter User ID to make admin:")
    bot.register_next_step_handler(message, process_add_admin)

def process_add_admin(message):
    try:
        new_admin = int(message.text)
        if add_admin_db(new_admin):
            bot.send_message(message.chat.id, f"✅ User {new_admin} is now admin!")
            try:
                bot.send_message(new_admin, "🎉 You are now an admin!")
            except:
                pass
        else:
            bot.send_message(message.chat.id, "❌ Error")
    except:
        bot.send_message(message.chat.id, "❌ Invalid ID")

@bot.message_handler(func=lambda message: message.text == "➖ Remove Admin")
def remove_admin_handler(message):
    user_id = message.from_user.id
    if user_id != OWNER_ID:
        bot.send_message(message.chat.id, "❌ Owner only")
        return
    
    bot.send_message(message.chat.id, "➖ Enter Admin ID to remove:")
    bot.register_next_step_handler(message, process_remove_admin)

def process_remove_admin(message):
    try:
        admin_id = int(message.text)
        if admin_id == OWNER_ID:
            bot.send_message(message.chat.id, "❌ Cannot remove owner")
            return
        
        if remove_admin_db(admin_id):
            bot.send_message(message.chat.id, f"✅ User {admin_id} is no longer admin")
            try:
                bot.send_message(admin_id, "ℹ️ You are no longer an admin")
            except:
                pass
        else:
            bot.send_message(message.chat.id, "❌ Error")
    except:
        bot.send_message(message.chat.id, "❌ Invalid ID")

@bot.message_handler(func=lambda message: message.text == "🗑 Delete User Files")
def delete_user_files_handler(message):
    user_id = message.from_user.id
    if user_id not in admin_ids:
        bot.send_message(message.chat.id, "❌ Admin only")
        return
    
    bot.send_message(message.chat.id, "🗑 Enter User ID to delete files:")
    bot.register_next_step_handler(message, process_delete_user_files)

def process_delete_user_files(message):
    try:
        target_user = int(message.text)
        if target_user in user_files:
            file_count = len(user_files[target_user])
            user_files[target_user] = []
            
            conn = sqlite3.connect(DATABASE_PATH, check_same_thread=False)
            c = conn.cursor()
            c.execute('DELETE FROM user_files WHERE user_id = ?', (target_user,))
            conn.commit()
            conn.close()
            
            bot.send_message(message.chat.id, f"✅ Deleted {file_count} files from user {target_user}")
        else:
            bot.send_message(message.chat.id, f"❌ User {target_user} has no files")
    except:
        bot.send_message(message.chat.id, "❌ Invalid ID")

@bot.message_handler(func=lambda message: message.text == "📈 CPU Usage")
def cpu_usage_handler(message):
    user_id = message.from_user.id
    if user_id not in admin_ids:
        bot.send_message(message.chat.id, "❌ Admin only")
        return
    bot.send_message(message.chat.id, get_cpu_usage())

@bot.message_handler(func=lambda message: message.text == "💾 RAM Usage")
def ram_usage_handler(message):
    user_id = message.from_user.id
    if user_id not in admin_ids:
        bot.send_message(message.chat.id, "❌ Admin only")
        return
    bot.send_message(message.chat.id, get_ram_usage())

@bot.message_handler(func=lambda message: message.text == "💽 Disk Usage")
def disk_usage_handler(message):
    user_id = message.from_user.id
    if user_id not in admin_ids:
        bot.send_message(message.chat.id, "❌ Admin only")
        return
    bot.send_message(message.chat.id, get_disk_usage())

@bot.message_handler(func=lambda message: message.text == "📜 System Logs")
def system_logs_handler(message):
    user_id = message.from_user.id
    if user_id not in admin_ids:
        bot.send_message(message.chat.id, "❌ Admin only")
        return
    bot.send_message(message.chat.id, get_system_info(), parse_mode='Markdown')

@bot.message_handler(func=lambda message: message.text == "📊 Active Processes")
def active_processes_handler(message):
    user_id = message.from_user.id
    if user_id not in admin_ids:
        bot.send_message(message.chat.id, "❌ Admin only")
        return
    bot.send_message(message.chat.id, get_active_processes())

@bot.message_handler(func=lambda message: message.text == "🧹 Cleanup Storage")
def cleanup_storage_handler(message):
    user_id = message.from_user.id
    if user_id not in admin_ids:
        bot.send_message(message.chat.id, "❌ Admin only")
        return
    
    try:
        total_size = 0
        for filename in os.listdir(UPLOAD_BOTS_DIR):
            filepath = os.path.join(UPLOAD_BOTS_DIR, filename)
            if os.path.isfile(filepath):
                total_size += os.path.getsize(filepath)
                os.remove(filepath)
        
        size_mb = total_size / (1024 * 1024)
        bot.send_message(message.chat.id, f"✅ Cleaned up {size_mb:.2f} MB")
    except Exception as e:
        bot.send_message(message.chat.id, f"❌ Error: {e}")

@bot.message_handler(func=lambda message: message.text == "📦 Backup Database")
def backup_database_handler(message):
    user_id = message.from_user.id
    if user_id != OWNER_ID:
        bot.send_message(message.chat.id, "❌ Owner only")
        return
    
    try:
        backup_file = os.path.join(BACKUP_DIR, f"backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.db")
        shutil.copy(DATABASE_PATH, backup_file)
        bot.send_message(message.chat.id, f"✅ Database backed up!")
        logger.info(f"Database backed up to {backup_file}")
    except Exception as e:
        bot.send_message(message.chat.id, f"❌ Error: {e}")

@bot.message_handler(func=lambda message: message.text == "♻ Restore Backup")
def restore_backup_handler(message):
    user_id = message.from_user.id
    if user_id != OWNER_ID:
        bot.send_message(message.chat.id, "❌ Owner only")
        return
    
    backups = os.listdir(BACKUP_DIR) if os.path.exists(BACKUP_DIR) else []
    if not backups:
        bot.send_message(message.chat.id, "❌ No backups found")
        return
    
    backup_list = "\n".join([f"📦 {b}" for b in backups[-5:]])
    bot.send_message(message.chat.id, f"Which backup to restore?\n{backup_list}")
    bot.register_next_step_handler(message, process_restore_backup)

def process_restore_backup(message):
    backup_file = os.path.join(BACKUP_DIR, message.text.strip())
    if os.path.exists(backup_file):
        try:
            shutil.copy(backup_file, DATABASE_PATH)
            bot.send_message(message.chat.id, "✅ Database restored!")
            logger.warning(f"Database restored from {backup_file}")
        except Exception as e:
            bot.send_message(message.chat.id, f"❌ Error: {e}")
    else:
        bot.send_message(message.chat.id, "❌ Backup not found")

@bot.message_handler(func=lambda message: message.text == "📢 Broadcast")
def broadcast_handler(message):
    user_id = message.from_user.id
    if user_id not in admin_ids:
        bot.send_message(message.chat.id, "❌ Admin only")
        return
    
    bot.send_message(message.chat.id, "📢 Enter broadcast message:")
    bot.register_next_step_handler(message, process_broadcast)

def process_broadcast(message):
    broadcast_msg = message.text
    count = 0
    for user_id in active_users:
        try:
            bot.send_message(user_id, f"📢 **Broadcast:**\n{broadcast_msg}", parse_mode='Markdown')
            count += 1
        except:
            pass
    
    bot.send_message(message.chat.id, f"✅ Sent to {count} users")
    logger.info(f"Broadcast sent to {count} users")

@bot.message_handler(func=lambda message: message.text == "📨 Send Notification")
def send_notification_handler(message):
    user_id = message.from_user.id
    if user_id not in admin_ids:
        bot.send_message(message.chat.id, "❌ Admin only")
        return
    
    bot.send_message(message.chat.id, "📨 Enter User ID:")
    bot.register_next_step_handler(message, process_notification_user)

def process_notification_user(message):
    try:
        target_user = int(message.text)
        bot.send_message(message.chat.id, "📝 Enter notification message:")
        bot.register_next_step_handler(message, lambda m: send_notification(m, target_user))
    except:
        bot.send_message(message.chat.id, "❌ Invalid ID")

def send_notification(message, target_user):
    notif_msg = message.text
    try:
        bot.send_message(target_user, f"📨 **Notification:**\n{notif_msg}", parse_mode='Markdown')
        bot.send_message(message.chat.id, f"✅ Sent to user {target_user}")
    except:
        bot.send_message(message.chat.id, f"❌ Failed to send to user {target_user}")

@bot.message_handler(func=lambda message: message.text == "🔄 Restart All Files")
def restart_all_files_handler(message):
    user_id = message.from_user.id
    if user_id not in admin_ids:
        bot.send_message(message.chat.id, "❌ Admin only")
        return
    
    count = 0
    for script_name in list(bot_scripts.keys()):
        if restart_script(script_name):
            count += 1
    
    bot.send_message(message.chat.id, f"✅ Restarted {count} bots")

@bot.message_handler(func=lambda message: message.text == "⛔ Stop All Files")
def stop_all_files_handler(message):
    user_id = message.from_user.id
    if user_id not in admin_ids:
        bot.send_message(message.chat.id, "❌ Admin only")
        return
    
    count = 0
    for script_name in list(bot_scripts.keys()):
        if stop_script(script_name):
            count += 1
    
    bot.send_message(message.chat.id, f"✅ Stopped {count} bots")

# --- Callback Query Handlers ---
@bot.callback_query_handler(func=lambda call: call.data.startswith("sleep_"))
def sleep_callback(call):
    user_id = call.from_user.id
    if user_id not in admin_ids:
        bot.answer_callback_query(call.id, "❌ Admin only", show_alert=True)
        return
    
    bot.answer_callback_query(call.id)
    
    if call.data == "sleep_off":
        disable_sleep_mode()
        bot.edit_message_text("⏰ Sleep mode disabled", call.message.chat.id, call.message.message_id)
    else:
        hours = int(call.data.split("_")[1])
        enable_sleep_mode(hours)
        bot.edit_message_text(f"😴 Sleep mode enabled for {hours}h", call.message.chat.id, call.message.message_id)

# --- Cleanup Function ---
def cleanup():
    logger.warning("🛑 Shutting down. Cleaning up processes...")
    for key in list(bot_scripts.keys()):
        try:
            stop_script(key)
        except:
            pass
    logger.warning("✅ Cleanup finished.")

atexit.register(cleanup)

# --- Main Execution ---
if __name__ == '__main__':
    logger.info("="*50)
    logger.info("🤖 TELEGRAM FILE HOSTING BOT - STARTING UP")
    logger.info(f"🐍 Python: {sys.version.split()[0]}")
    logger.info(f"📁 Base Dir: {BASE_DIR}")
    logger.info(f"🔑 Owner ID: {OWNER_ID}")
    logger.info("="*50)
    
    init_db()
    load_data()
    keep_alive()
    
    logger.info("🚀 Bot is now running! Waiting for messages...")
    
    try:
        bot.infinity_polling(logger_level=logging.INFO, timeout=60, long_polling_timeout=30)
    except KeyboardInterrupt:
        logger.warning("⚠️ Bot interrupted by user")
        cleanup()
    except Exception as e:
        logger.error(f"💥 Critical error: {e}")
        cleanup()
