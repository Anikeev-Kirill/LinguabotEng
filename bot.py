"""
🇬🇧 EnglishBot — Telegram-бот для изучения английского
- Онлайн-переводчик (безлимит)
- Слово дня + Идиома дня (автоотправка)
- Пользовательские списки слов с автопереводом
- Flashcard-режим
- 15+ готовых тем
- Аудио произношение
- Статистика и стрики
- Интерфейс RU / EN
"""

import os, logging, sqlite3, random, io
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, CallbackQueryHandler,
    MessageHandler, ContextTypes, filters
)

BOT_TOKEN = os.getenv("BOT_TOKEN", "YOUR_BOT_TOKEN_HERE")
DB_PATH = Path(__file__).parent / "english.db"

logging.basicConfig(format="%(asctime)s - %(levelname)s - %(message)s", level=logging.INFO)
logger = logging.getLogger(__name__)

from words_data import WORDS, IDIOMS, TOPICS

# ─── Translations ────────────────────────────────────────────
T = {
    "welcome": {
        "ru": "🇬🇧 *EnglishBot* — учи английский!\n\n• 🔄 Переводчик — пиши любое слово\n• 📖 Слово и идиома дня\n• 📝 Свои списки слов\n• 🎴 Flashcards\n• 📚 Темы (15+ готовых)\n• 🔊 Произношение\n\nНажми /menu!",
        "en": "🇬🇧 *EnglishBot* — learn English!\n\n• 🔄 Translator — type any word\n• 📖 Word & idiom of the day\n• 📝 Custom word lists\n• 🎴 Flashcards\n• 📚 Topics (15+ ready)\n• 🔊 Pronunciation\n\nPress /menu!",
    },
    "menu": {"ru": "🇬🇧 *EnglishBot — Меню*", "en": "🇬🇧 *EnglishBot — Menu*"},
    "btn_translate": {"ru": "🔄 Перевести", "en": "🔄 Translate"},
    "btn_word": {"ru": "📖 Слово дня", "en": "📖 Word of the day"},
    "btn_idiom": {"ru": "💬 Идиома дня", "en": "💬 Idiom of the day"},
    "btn_lists": {"ru": "📝 Мои списки", "en": "📝 My lists"},
    "btn_flash": {"ru": "🎴 Flashcards", "en": "🎴 Flashcards"},
    "btn_topics": {"ru": "📚 Темы", "en": "📚 Topics"},
    "btn_stats": {"ru": "📊 Статистика", "en": "📊 Statistics"},
    "btn_settings": {"ru": "⚙️ Настройки", "en": "⚙️ Settings"},
    "btn_menu": {"ru": "◀️ Меню", "en": "◀️ Menu"},
    "btn_audio": {"ru": "🔊 Произношение", "en": "🔊 Audio"},
    "btn_lang": {"ru": "🌍 Язык", "en": "🌍 Language"},
    "btn_daily": {"ru": "🕐 Автоотправка", "en": "🕐 Daily send"},
    "translate_prompt": {"ru": "🔄 Напиши слово или фразу для перевода:", "en": "🔄 Type a word or phrase to translate:"},
    "translate_error": {"ru": "❌ Не удалось перевести. Попробуй снова.", "en": "❌ Translation failed. Try again."},
    "lists_empty": {"ru": "📝 У тебя пока нет списков.\nСоздай первый!", "en": "📝 No lists yet.\nCreate your first one!"},
    "btn_new_list": {"ru": "➕ Новый список", "en": "➕ New list"},
    "new_list_name": {"ru": "📝 Напиши название списка:", "en": "📝 Enter list name:"},
    "list_created": {"ru": "✅ Список *{}* создан!", "en": "✅ List *{}* created!"},
    "btn_add_word": {"ru": "➕ Добавить слово", "en": "➕ Add word"},
    "add_word_prompt": {"ru": "Напиши английское слово или фразу:", "en": "Type an English word or phrase:"},
    "word_added": {"ru": "✅ Добавлено!\n\n🔤 *{}*\n📝 {}", "en": "✅ Added!\n\n🔤 *{}*\n📝 {}"},
    "btn_more_word": {"ru": "➕ Ещё слово", "en": "➕ More word"},
    "flash_empty": {"ru": "❌ Нет слов для карточек.\nДобавь слова в списки!", "en": "❌ No words for flashcards.\nAdd words to your lists!"},
    "flash_word": {"ru": "🎴 Как переводится:\n\n*{}*", "en": "🎴 What does this mean:\n\n*{}*"},
    "btn_show_answer": {"ru": "👁 Показать ответ", "en": "👁 Show answer"},
    "btn_know": {"ru": "✅ Знаю", "en": "✅ Know"},
    "btn_dont_know": {"ru": "❌ Не знаю", "en": "❌ Don't know"},
    "btn_next": {"ru": "➡️ Следующая", "en": "➡️ Next"},
    "flash_answer": {"ru": "🎴 *{}*\n📝 {}", "en": "🎴 *{}*\n📝 {}"},
    "topics_title": {"ru": "📚 *Выбери тему:*", "en": "📚 *Choose a topic:*"},
    "topic_words": {"ru": "📚 *{}*\n\nСлова {}-{}:\n", "en": "📚 *{}*\n\nWords {}-{}:\n"},
    "btn_next_15": {"ru": "➡️ Следующие 15", "en": "➡️ Next 15"},
    "btn_test": {"ru": "🧠 Тест по теме", "en": "🧠 Test topic"},
    "daily_setup": {"ru": "🕐 В какое время присылать слово и идиому дня?\n(например: `10:00`)\n\n`0` чтобы отключить:", "en": "🕐 What time for daily word & idiom?\n(e.g. `10:00`)\n\n`0` to disable:"},
    "daily_set": {"ru": "✅ Ежедневная отправка в {}", "en": "✅ Daily send at {}"},
    "daily_off": {"ru": "🔕 Ежедневная отправка отключена", "en": "🔕 Daily send disabled"},
    "tz_prompt": {"ru": "🕐 Часовой пояс UTC (например: +3 для Москвы):", "en": "🕐 UTC timezone (e.g. +3 for Moscow):"},
    "tz_set": {"ru": "✅ Часовой пояс: UTC{}", "en": "✅ Timezone: UTC{}"},
    "stats_text": {"ru": "📊 *Статистика*\n\n📖 Слов изучено: {}\n📝 Слов в списках: {}\n📚 Списков: {}\n🎴 Flashcards пройдено: {}\n🔥 Стрик: {} дней", "en": "📊 *Statistics*\n\n📖 Words learned: {}\n📝 Words in lists: {}\n📚 Lists: {}\n🎴 Flashcards done: {}\n🔥 Streak: {} days"},
    "lang_set": {"ru": "✅ Язык: Русский", "en": "✅ Language: English"},
    "press_menu": {"ru": "Нажми /menu 🇬🇧", "en": "Press /menu 🇬🇧"},
    "deleted": {"ru": "🗑 Удалено!", "en": "🗑 Deleted!"},
    "btn_del_list": {"ru": "🗑 Удалить список", "en": "🗑 Delete list"},
    "help": {
        "ru": "🇬🇧 *EnglishBot*\n\n/menu — главное меню\n/translate — перевести\n/word — слово дня\n/idiom — идиома дня\n/lists — мои списки\n/flash — flashcards\n/topics — темы\n/stats — статистика\n/lang — язык\n/help — справка\n\n💡 Просто напиши любое слово — бот переведёт!",
        "en": "🇬🇧 *EnglishBot*\n\n/menu — main menu\n/translate — translate\n/word — word of the day\n/idiom — idiom of the day\n/lists — my lists\n/flash — flashcards\n/topics — topics\n/stats — statistics\n/lang — language\n/help — help\n\n💡 Just type any word — bot will translate!",
    },
}


# ─── Database ────────────────────────────────────────────────

def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            user_id      INTEGER PRIMARY KEY,
            lang         TEXT DEFAULT 'ru',
            utc_offset   INTEGER DEFAULT 3,
            daily_time   TEXT DEFAULT '',
            streak       INTEGER DEFAULT 0,
            last_active  TEXT DEFAULT '',
            words_learned INTEGER DEFAULT 0,
            flash_done   INTEGER DEFAULT 0,
            word_index   INTEGER DEFAULT 0,
            idiom_index  INTEGER DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS word_lists (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id  INTEGER NOT NULL,
            name     TEXT NOT NULL,
            created_at TEXT DEFAULT (datetime('now'))
        );
        CREATE TABLE IF NOT EXISTS list_words (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            list_id  INTEGER NOT NULL,
            word     TEXT NOT NULL,
            translation TEXT NOT NULL,
            score    INTEGER DEFAULT 0,
            created_at TEXT DEFAULT (datetime('now'))
        );
    """)
    conn.commit(); conn.close()

def ensure_user(uid):
    conn = sqlite3.connect(DB_PATH)
    conn.execute("INSERT OR IGNORE INTO users (user_id) VALUES (?)", (uid,))
    conn.commit(); conn.close()

def get_user(uid):
    conn = sqlite3.connect(DB_PATH); conn.row_factory = sqlite3.Row
    r = conn.execute("SELECT * FROM users WHERE user_id=?", (uid,)).fetchone()
    conn.close(); return dict(r) if r else None

def set_user_field(uid, field, value):
    conn = sqlite3.connect(DB_PATH)
    conn.execute(f"UPDATE users SET {field}=? WHERE user_id=?", (value, uid))
    conn.commit(); conn.close()

def get_lang(uid):
    u = get_user(uid); return u["lang"] if u else "ru"

def t(key, uid):
    lang = get_lang(uid); return T[key].get(lang, T[key].get("en", ""))

def user_now(uid):
    u = get_user(uid); offset = u["utc_offset"] if u else 3
    return datetime.now(ZoneInfo("UTC")) + timedelta(hours=offset)

# ── Lists ──
def create_list(uid, name):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.execute("INSERT INTO word_lists (user_id, name) VALUES (?,?)", (uid, name))
    lid = cur.lastrowid; conn.commit(); conn.close(); return lid

def get_lists(uid):
    conn = sqlite3.connect(DB_PATH); conn.row_factory = sqlite3.Row
    rows = conn.execute("SELECT * FROM word_lists WHERE user_id=? ORDER BY id", (uid,)).fetchall()
    conn.close(); return [dict(r) for r in rows]

def delete_list(lid):
    conn = sqlite3.connect(DB_PATH)
    conn.execute("DELETE FROM list_words WHERE list_id=?", (lid,))
    conn.execute("DELETE FROM word_lists WHERE id=?", (lid,))
    conn.commit(); conn.close()

def add_list_word(lid, word, translation):
    conn = sqlite3.connect(DB_PATH)
    conn.execute("INSERT INTO list_words (list_id, word, translation) VALUES (?,?,?)", (lid, word, translation))
    conn.commit(); conn.close()

def get_list_words(lid):
    conn = sqlite3.connect(DB_PATH); conn.row_factory = sqlite3.Row
    rows = conn.execute("SELECT * FROM list_words WHERE list_id=? ORDER BY id", (lid,)).fetchall()
    conn.close(); return [dict(r) for r in rows]

def delete_list_word(wid):
    conn = sqlite3.connect(DB_PATH)
    conn.execute("DELETE FROM list_words WHERE id=?", (wid,))
    conn.commit(); conn.close()

def get_all_user_words(uid):
    conn = sqlite3.connect(DB_PATH); conn.row_factory = sqlite3.Row
    rows = conn.execute(
        "SELECT lw.* FROM list_words lw JOIN word_lists wl ON lw.list_id=wl.id WHERE wl.user_id=?", (uid,)
    ).fetchall()
    conn.close(); return [dict(r) for r in rows]

def count_user_words(uid):
    conn = sqlite3.connect(DB_PATH)
    r = conn.execute("SELECT COUNT(*) FROM list_words lw JOIN word_lists wl ON lw.list_id=wl.id WHERE wl.user_id=?", (uid,)).fetchone()
    conn.close(); return r[0]

def count_user_lists(uid):
    conn = sqlite3.connect(DB_PATH)
    r = conn.execute("SELECT COUNT(*) FROM word_lists WHERE user_id=?", (uid,)).fetchone()
    conn.close(); return r[0]

def update_word_score(wid, delta):
    conn = sqlite3.connect(DB_PATH)
    conn.execute("UPDATE list_words SET score=score+? WHERE id=?", (delta, wid))
    conn.commit(); conn.close()

def update_streak(uid):
    u = get_user(uid); today = user_now(uid).strftime("%Y-%m-%d")
    last = u.get("last_active", "")
    yesterday = (datetime.strptime(today, "%Y-%m-%d") - timedelta(days=1)).strftime("%Y-%m-%d") if today else ""
    conn = sqlite3.connect(DB_PATH)
    if last == yesterday:
        conn.execute("UPDATE users SET streak=streak+1, last_active=? WHERE user_id=?", (today, uid))
    elif last != today:
        conn.execute("UPDATE users SET streak=1, last_active=? WHERE user_id=?", (today, uid))
    conn.commit(); conn.close()


# ─── Translation ─────────────────────────────────────────────

def translate_text(text, source="auto", target="ru"):
    try:
        from deep_translator import GoogleTranslator
        result = GoogleTranslator(source=source, target=target).translate(text)
        return result
    except Exception as e:
        logger.error(f"Translation error: {e}")
        return None

def detect_and_translate(text):
    """Detect language and translate RU<->EN."""
    has_russian = any('\u0400' <= c <= '\u04FF' for c in text)
    if has_russian:
        result = translate_text(text, source="ru", target="en")
        direction = "ru→en"
    else:
        result = translate_text(text, source="en", target="ru")
        direction = "en→ru"
    return result, direction


# ─── Audio ───────────────────────────────────────────────────

def get_audio(text, lang="en"):
    try:
        from gtts import gTTS
        tts = gTTS(text=text, lang=lang, slow=False)
        buf = io.BytesIO()
        tts.write_to_fp(buf)
        buf.seek(0)
        return buf
    except Exception as e:
        logger.error(f"TTS error: {e}")
        return None


# ─── Commands ────────────────────────────────────────────────

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id; ensure_user(uid)
    kb = InlineKeyboardMarkup([
        [InlineKeyboardButton("🇷🇺 Русский", callback_data="lang_ru")],
        [InlineKeyboardButton("🇬🇧 English", callback_data="lang_en")],
    ])
    await update.message.reply_text("🌍 Выбери язык / Choose language:", reply_markup=kb)

async def menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id; ensure_user(uid)
    buttons = [
        [InlineKeyboardButton(t("btn_translate", uid), callback_data="translate"),
         InlineKeyboardButton(t("btn_word", uid), callback_data="word_day")],
        [InlineKeyboardButton(t("btn_idiom", uid), callback_data="idiom_day"),
         InlineKeyboardButton(t("btn_lists", uid), callback_data="lists")],
        [InlineKeyboardButton(t("btn_flash", uid), callback_data="flash"),
         InlineKeyboardButton(t("btn_topics", uid), callback_data="topics")],
        [InlineKeyboardButton(t("btn_stats", uid), callback_data="stats"),
         InlineKeyboardButton(t("btn_settings", uid), callback_data="settings")],
    ]
    await update.message.reply_text(t("menu", uid), parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(buttons))

async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(t("help", update.effective_user.id), parse_mode="Markdown")

async def word_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await send_word_of_day(update.effective_user.id, context)

async def idiom_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await send_idiom_of_day(update.effective_user.id, context)

async def translate_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    context.user_data["state"] = "translating"
    await update.message.reply_text(t("translate_prompt", uid))

async def lists_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await show_lists(update.message, update.effective_user.id)

async def flash_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await start_flashcard(update.message, update.effective_user.id, context)

async def topics_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await show_topics(update.message, update.effective_user.id)

async def stats_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await show_stats(update.message, update.effective_user.id)

async def lang_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    kb = InlineKeyboardMarkup([
        [InlineKeyboardButton("🇷🇺 Русский", callback_data="lang_ru")],
        [InlineKeyboardButton("🇬🇧 English", callback_data="lang_en")],
    ])
    await update.message.reply_text("🌍", reply_markup=kb)


# ─── Word & Idiom of the Day ────────────────────────────────

async def send_word_of_day(uid, context, chat_id=None):
    u = get_user(uid)
    idx = u["word_index"] % len(WORDS)
    word, trans, example = WORDS[idx]
    set_user_field(uid, "word_index", idx + 1)
    set_user_field(uid, "words_learned", u["words_learned"] + 1)
    update_streak(uid)

    text = f"📖 *Word of the Day*\n\n🔤 *{word}*\n📝 {trans}\n📖 _{example}_"
    buttons = [[
        InlineKeyboardButton("🔊", callback_data=f"audio_{word}"),
        InlineKeyboardButton("➡️", callback_data="word_day"),
    ]]

    target = chat_id or uid
    try:
        await context.bot.send_message(target, text, parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(buttons))
    except Exception as e:
        logger.error(f"Send word error: {e}")

async def send_idiom_of_day(uid, context, chat_id=None):
    u = get_user(uid)
    idx = u["idiom_index"] % len(IDIOMS)
    idiom, meaning, example = IDIOMS[idx]
    set_user_field(uid, "idiom_index", idx + 1)

    text = f"💬 *Idiom of the Day*\n\n🗣 *{idiom}*\n📝 {meaning}\n📖 _{example}_"
    buttons = [[InlineKeyboardButton("➡️", callback_data="idiom_day")]]

    target = chat_id or uid
    try:
        await context.bot.send_message(target, text, parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(buttons))
    except Exception as e:
        logger.error(f"Send idiom error: {e}")


# ─── Lists ───────────────────────────────────────────────────

async def show_lists(target, uid):
    lists = get_lists(uid)
    if not lists:
        buttons = [[InlineKeyboardButton(t("btn_new_list", uid), callback_data="new_list")],
                    [InlineKeyboardButton(t("btn_menu", uid), callback_data="go_menu")]]
        await target.reply_text(t("lists_empty", uid), reply_markup=InlineKeyboardMarkup(buttons))
        return
    buttons = []
    for lst in lists:
        wcount = len(get_list_words(lst["id"]))
        buttons.append([InlineKeyboardButton(f"📝 {lst['name']} ({wcount})", callback_data=f"viewlist_{lst['id']}")])
    buttons.append([InlineKeyboardButton(t("btn_new_list", uid), callback_data="new_list")])
    buttons.append([InlineKeyboardButton(t("btn_menu", uid), callback_data="go_menu")])
    await target.reply_text(t("btn_lists", uid), reply_markup=InlineKeyboardMarkup(buttons))


# ─── Flashcards ──────────────────────────────────────────────

async def start_flashcard(target, uid, context):
    words = get_all_user_words(uid)
    # Add words from WORDS database too
    all_words = [(w["word"], w["translation"], w["id"]) for w in words]

    if not all_words:
        await target.reply_text(t("flash_empty", uid))
        return

    # Sort by score (lowest first = least known)
    random.shuffle(all_words)
    word, trans, wid = all_words[0]
    context.user_data["flash_word"] = word
    context.user_data["flash_trans"] = trans
    context.user_data["flash_wid"] = wid

    buttons = [[InlineKeyboardButton(t("btn_show_answer", uid), callback_data="flash_show")]]
    await target.reply_text(t("flash_word", uid).format(word), parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(buttons))


# ─── Topics ──────────────────────────────────────────────────

async def show_topics(target, uid):
    buttons = []
    row = []
    for i, (name, _) in enumerate(TOPICS):
        row.append(InlineKeyboardButton(name, callback_data=f"topic_{i}_0"))
        if len(row) == 2:
            buttons.append(row); row = []
    if row:
        buttons.append(row)
    buttons.append([InlineKeyboardButton(t("btn_menu", uid), callback_data="go_menu")])
    await target.reply_text(t("topics_title", uid), parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(buttons))


# ─── Stats ───────────────────────────────────────────────────

async def show_stats(target, uid):
    u = get_user(uid)
    wcount = count_user_words(uid)
    lcount = count_user_lists(uid)
    text = t("stats_text", uid).format(u["words_learned"], wcount, lcount, u["flash_done"], u["streak"])
    await target.reply_text(text, parse_mode="Markdown")


# ─── Callbacks ───────────────────────────────────────────────

async def button_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query; await query.answer()
    uid = query.from_user.id; data = query.data; ensure_user(uid)

    if data.startswith("lang_"):
        lang = data.replace("lang_", "")
        set_user_field(uid, "lang", lang)
        if lang == "ru":
            context.user_data["state"] = "waiting_tz"
            await query.message.reply_text(t("lang_set", uid) + "\n\n" + t("tz_prompt", uid), parse_mode="Markdown")
        else:
            context.user_data["state"] = "waiting_tz"
            await query.message.reply_text(t("lang_set", uid) + "\n\n" + t("tz_prompt", uid), parse_mode="Markdown")

    elif data == "translate":
        context.user_data["state"] = "translating"
        await query.message.reply_text(t("translate_prompt", uid))

    elif data == "word_day":
        await send_word_of_day(uid, context, query.message.chat_id)

    elif data == "idiom_day":
        await send_idiom_of_day(uid, context, query.message.chat_id)

    elif data == "lists":
        await show_lists(query.message, uid)

    elif data == "new_list":
        context.user_data["state"] = "waiting_list_name"
        await query.message.reply_text(t("new_list_name", uid))

    elif data.startswith("viewlist_"):
        lid = int(data.replace("viewlist_", ""))
        words = get_list_words(lid)
        conn = sqlite3.connect(DB_PATH); conn.row_factory = sqlite3.Row
        lst = conn.execute("SELECT * FROM word_lists WHERE id=?", (lid,)).fetchone()
        conn.close()
        if not lst:
            return

        lines = [f"📝 *{lst['name']}*\n"]
        for w in words:
            lines.append(f"🔤 *{w['word']}* — {w['translation']}")
        if not words:
            lines.append("(пусто / empty)")

        buttons = [
            [InlineKeyboardButton(t("btn_add_word", uid), callback_data=f"addword_{lid}")],
        ]
        if words:
            buttons.append([InlineKeyboardButton("🧠 Тест", callback_data=f"testlist_{lid}")])
            # Show delete buttons for words
            for w in words[-5:]:
                buttons.append([InlineKeyboardButton(f"🗑 {w['word']}", callback_data=f"delword_{w['id']}")])
        buttons.append([InlineKeyboardButton(t("btn_del_list", uid), callback_data=f"dellist_{lid}")])
        buttons.append([InlineKeyboardButton(t("btn_menu", uid), callback_data="lists")])

        text = "\n".join(lines)
        if len(text) > 4000:
            text = text[:4000] + "..."
        await query.message.reply_text(text, parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(buttons))

    elif data.startswith("addword_"):
        lid = int(data.replace("addword_", ""))
        context.user_data["add_to_list"] = lid
        context.user_data["state"] = "waiting_word"
        await query.message.reply_text(t("add_word_prompt", uid))

    elif data.startswith("delword_"):
        wid = int(data.replace("delword_", ""))
        delete_list_word(wid)
        await query.message.reply_text(t("deleted", uid))

    elif data.startswith("dellist_"):
        lid = int(data.replace("dellist_", ""))
        delete_list(lid)
        await query.message.reply_text(t("deleted", uid))
        await show_lists(query.message, uid)

    elif data.startswith("testlist_"):
        lid = int(data.replace("testlist_", ""))
        words = get_list_words(lid)
        if not words:
            return
        w = random.choice(words)
        context.user_data["flash_word"] = w["word"]
        context.user_data["flash_trans"] = w["translation"]
        context.user_data["flash_wid"] = w["id"]
        context.user_data["flash_list"] = lid
        buttons = [[InlineKeyboardButton(t("btn_show_answer", uid), callback_data="flash_show")]]
        await query.message.reply_text(t("flash_word", uid).format(w["word"]), parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(buttons))

    elif data == "flash":
        await start_flashcard(query.message, uid, context)

    elif data == "flash_show":
        word = context.user_data.get("flash_word", "?")
        trans = context.user_data.get("flash_trans", "?")
        buttons = [
            [InlineKeyboardButton(t("btn_know", uid), callback_data="flash_know"),
             InlineKeyboardButton(t("btn_dont_know", uid), callback_data="flash_dont")],
            [InlineKeyboardButton("🔊", callback_data=f"audio_{word}")],
        ]
        await query.message.reply_text(t("flash_answer", uid).format(word, trans), parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(buttons))

    elif data == "flash_know":
        wid = context.user_data.get("flash_wid")
        if wid:
            update_word_score(wid, 1)
        u = get_user(uid)
        set_user_field(uid, "flash_done", u["flash_done"] + 1)
        lid = context.user_data.get("flash_list")
        if lid:
            words = get_list_words(lid)
            if words:
                w = random.choice(words)
                context.user_data["flash_word"] = w["word"]
                context.user_data["flash_trans"] = w["translation"]
                context.user_data["flash_wid"] = w["id"]
                buttons = [[InlineKeyboardButton(t("btn_show_answer", uid), callback_data="flash_show")]]
                await query.message.reply_text(t("flash_word", uid).format(w["word"]), parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(buttons))
                return
        await start_flashcard(query.message, uid, context)

    elif data == "flash_dont":
        wid = context.user_data.get("flash_wid")
        if wid:
            update_word_score(wid, -1)
        u = get_user(uid)
        set_user_field(uid, "flash_done", u["flash_done"] + 1)
        lid = context.user_data.get("flash_list")
        if lid:
            words = get_list_words(lid)
            if words:
                w = random.choice(words)
                context.user_data["flash_word"] = w["word"]
                context.user_data["flash_trans"] = w["translation"]
                context.user_data["flash_wid"] = w["id"]
                buttons = [[InlineKeyboardButton(t("btn_show_answer", uid), callback_data="flash_show")]]
                await query.message.reply_text(t("flash_word", uid).format(w["word"]), parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(buttons))
                return
        await start_flashcard(query.message, uid, context)

    elif data == "topics":
        await show_topics(query.message, uid)

    elif data.startswith("topic_"):
        parts = data.split("_")
        topic_idx = int(parts[1])
        offset = int(parts[2])
        if topic_idx >= len(TOPICS):
            return
        name, words = TOPICS[topic_idx]
        chunk = words[offset:offset+15]
        if not chunk:
            chunk = words[:15]; offset = 0

        lines = [t("topic_words", uid).format(name, offset+1, offset+len(chunk))]
        for w, tr in chunk:
            lines.append(f"🔤 *{w}* — {tr}")

        buttons = []
        if offset + 15 < len(words):
            buttons.append([InlineKeyboardButton(t("btn_next_15", uid), callback_data=f"topic_{topic_idx}_{offset+15}")])
        elif offset > 0:
            buttons.append([InlineKeyboardButton("⬅️", callback_data=f"topic_{topic_idx}_0")])
        buttons.append([InlineKeyboardButton(t("btn_topics", uid), callback_data="topics")])
        buttons.append([InlineKeyboardButton(t("btn_menu", uid), callback_data="go_menu")])

        await query.message.reply_text("\n".join(lines), parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(buttons))

    elif data.startswith("audio_"):
        word = data.replace("audio_", "")
        audio = get_audio(word)
        if audio:
            await query.message.reply_voice(audio)
        else:
            await query.message.reply_text("❌ Audio unavailable")

    elif data == "stats":
        await show_stats(query.message, uid)

    elif data == "settings":
        buttons = [
            [InlineKeyboardButton(t("btn_lang", uid), callback_data="change_lang")],
            [InlineKeyboardButton(t("btn_daily", uid), callback_data="setup_daily")],
            [InlineKeyboardButton("🕐 UTC", callback_data="change_tz")],
            [InlineKeyboardButton(t("btn_menu", uid), callback_data="go_menu")],
        ]
        await query.message.reply_text(t("btn_settings", uid), reply_markup=InlineKeyboardMarkup(buttons))

    elif data == "change_lang":
        kb = InlineKeyboardMarkup([
            [InlineKeyboardButton("🇷🇺 Русский", callback_data="lang_ru")],
            [InlineKeyboardButton("🇬🇧 English", callback_data="lang_en")],
        ])
        await query.message.reply_text("🌍", reply_markup=kb)

    elif data == "change_tz":
        context.user_data["state"] = "waiting_tz"
        await query.message.reply_text(t("tz_prompt", uid), parse_mode="Markdown")

    elif data == "setup_daily":
        context.user_data["state"] = "waiting_daily"
        await query.message.reply_text(t("daily_setup", uid), parse_mode="Markdown")

    elif data == "go_menu":
        await query.message.reply_text(t("press_menu", uid))


# ─── Text Handler ────────────────────────────────────────────

async def text_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id; text = update.message.text.strip()
    state = context.user_data.get("state", ""); ensure_user(uid)

    if state == "waiting_tz":
        try:
            offset = int(text.replace("+", "").replace("UTC", "").replace("utc", "").strip())
            if not -12 <= offset <= 14: raise ValueError
        except ValueError:
            await update.message.reply_text("❌ -12 to +14"); return
        set_user_field(uid, "utc_offset", offset)
        context.user_data["state"] = ""
        sign = f"+{offset}" if offset >= 0 else str(offset)
        await update.message.reply_text(t("tz_set", uid).format(sign) + "\n\n" + t("press_menu", uid), parse_mode="Markdown")

    elif state == "waiting_daily":
        if text == "0":
            set_user_field(uid, "daily_time", "")
            context.user_data["state"] = ""
            await update.message.reply_text(t("daily_off", uid)); return
        if ":" not in text:
            await update.message.reply_text("❌ HH:MM"); return
        try:
            h, m = text.split(":"); time_str = f"{int(h):02d}:{int(m):02d}"
        except: await update.message.reply_text("❌ HH:MM"); return
        set_user_field(uid, "daily_time", time_str)
        context.user_data["state"] = ""
        await update.message.reply_text(t("daily_set", uid).format(time_str) + "\n\n" + t("press_menu", uid))

    elif state == "translating":
        result, direction = detect_and_translate(text)
        if result:
            context.user_data["state"] = "translating"  # stay in translate mode
            buttons = [[InlineKeyboardButton("🔊", callback_data=f"audio_{text if direction=='ru→en' else ''}")]]
            if direction == "en→ru":
                buttons = [[InlineKeyboardButton("🔊", callback_data=f"audio_{text}")]]
            await update.message.reply_text(
                f"🔄 *{direction.upper()}*\n\n🔤 {text}\n📝 *{result}*",
                parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(buttons),
            )
        else:
            await update.message.reply_text(t("translate_error", uid))

    elif state == "waiting_list_name":
        lid = create_list(uid, text)
        context.user_data["state"] = ""
        buttons = [
            [InlineKeyboardButton(t("btn_add_word", uid), callback_data=f"addword_{lid}")],
            [InlineKeyboardButton(t("btn_menu", uid), callback_data="lists")],
        ]
        await update.message.reply_text(t("list_created", uid).format(text), parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(buttons))

    elif state == "waiting_word":
        lid = context.user_data.get("add_to_list")
        if not lid:
            context.user_data["state"] = ""; return
        # Auto-translate
        translation = translate_text(text, source="en", target="ru")
        if not translation:
            translation = "?"
        add_list_word(lid, text, translation)
        buttons = [
            [InlineKeyboardButton(t("btn_more_word", uid), callback_data=f"addword_{lid}"),
             InlineKeyboardButton("📝", callback_data=f"viewlist_{lid}")],
        ]
        await update.message.reply_text(
            t("word_added", uid).format(text, translation),
            parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(buttons),
        )

    else:
        # Default: try to translate
        result, direction = detect_and_translate(text)
        if result and len(text.split()) <= 10:
            en_word = text if direction == "en→ru" else result
            buttons = [[InlineKeyboardButton("🔊", callback_data=f"audio_{en_word}")]]
            await update.message.reply_text(
                f"🔄 {text} → *{result}*",
                parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(buttons),
            )
        else:
            await update.message.reply_text(t("press_menu", uid))


# ─── Background Jobs ────────────────────────────────────────

async def daily_send(context: ContextTypes.DEFAULT_TYPE):
    conn = sqlite3.connect(DB_PATH); conn.row_factory = sqlite3.Row
    users = conn.execute("SELECT * FROM users WHERE daily_time != ''").fetchall()
    conn.close()
    for u in users:
        uid = u["user_id"]
        now = user_now(uid)
        current_time = now.strftime("%H:%M")
        if u["daily_time"] == current_time:
            await send_word_of_day(uid, context)
            await send_idiom_of_day(uid, context)


# ─── Main ────────────────────────────────────────────────────

def main():
    init_db()
    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_cmd))
    app.add_handler(CommandHandler("menu", menu))
    app.add_handler(CommandHandler("word", word_cmd))
    app.add_handler(CommandHandler("idiom", idiom_cmd))
    app.add_handler(CommandHandler("translate", translate_cmd))
    app.add_handler(CommandHandler("lists", lists_cmd))
    app.add_handler(CommandHandler("flash", flash_cmd))
    app.add_handler(CommandHandler("topics", topics_cmd))
    app.add_handler(CommandHandler("stats", stats_cmd))
    app.add_handler(CommandHandler("lang", lang_cmd))
    app.add_handler(CallbackQueryHandler(button_callback))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, text_handler))

    app.job_queue.run_repeating(daily_send, interval=60, first=10)

    logger.info("🇬🇧 EnglishBot запущен!")
    app.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == "__main__":
    main()
