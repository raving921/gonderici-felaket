import asyncio
import logging
import os
import json
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.types import (
    InlineKeyboardMarkup, InlineKeyboardButton,
    ReplyKeyboardMarkup, KeyboardButton
)
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
ADMIN_IDS_RAW = os.getenv("ADMIN_IDS", "")
ADMIN_IDS = [int(x.strip()) for x in ADMIN_IDS_RAW.split(",") if x.strip().isdigit()]

DATA_FILE = "media_data.json"

def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"categories": {}}

def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

class AdminStates(StatesGroup):
    waiting_category_name = State()
    waiting_media = State()
    waiting_delete_category = State()
    waiting_rename_old = State()
    waiting_rename_new = State()

def is_admin(user_id: int) -> bool:
    return user_id in ADMIN_IDS

def main_menu_keyboard(user_id: int):
    buttons = [[KeyboardButton(text="📁 Dosyalara Göz At")]]
    if is_admin(user_id):
        buttons.append([KeyboardButton(text="⚙️ Admin Paneli")])
    return ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True)

def admin_panel_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="➕ Yeni Kategori Ekle")],
            [KeyboardButton(text="📤 Kategoriye Medya Yükle")],
            [KeyboardButton(text="🗑️ Kategori Sil")],
            [KeyboardButton(text="✏️ Kategori Adı Değiştir")],
            [KeyboardButton(text="📊 İstatistikler")],
            [KeyboardButton(text="🔙 Ana Menüye Dön")],
        ],
        resize_keyboard=True
    )

def categories_keyboard(data: dict, prefix: str = "cat"):
    categories = data.get("categories", {})
    buttons = []
    for cat_name in categories.keys():
        count = len(categories[cat_name].get("media", []))
        buttons.append([InlineKeyboardButton(
            text=f"📂 {cat_name} ({count} dosya)",
            callback_data=f"{prefix}:{cat_name}"
        )])
    if not buttons:
        buttons.append([InlineKeyboardButton(text="❌ Henüz kategori yok", callback_data="none")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)

def media_list_keyboard(cat_name: str, media_list: list):
    buttons = []
    for i, media in enumerate(media_list):
        emoji = "🎬" if media["type"] == "video" else "🖼️" if media["type"] == "photo" else "📄"
        label = media.get("label", f"Dosya {i+1}")
        buttons.append([InlineKeyboardButton(
            text=f"{emoji} {label}",
            callback_data=f"send:{cat_name}:{i}"
        )])
    buttons.append([InlineKeyboardButton(text="🔙 Kategorilere Dön", callback_data="back_cats")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher(storage=MemoryStorage())

# ── /start ──────────────────────────────────────────────────────────────────
@dp.message(Command("start"))
async def cmd_start(message: types.Message, state: FSMContext):
    await state.clear()
    name = message.from_user.first_name
    role = "👑 Admin" if is_admin(message.from_user.id) else "👤 Kullanıcı"
    await message.answer(
        f"Merhaba {name}! {role}\n\n"
        "📦 Bu bot, fotoğraf ve videolara kategorili şekilde erişmeni sağlar.\n"
        "Aşağıdan başlayabilirsin 👇",
        reply_markup=main_menu_keyboard(message.from_user.id)
    )

# ── Ana Menü ─────────────────────────────────────────────────────────────────
@dp.message(F.text == "📁 Dosyalara Göz At")
async def browse_files(message: types.Message, state: FSMContext):
    await state.clear()
    data = load_data()
    await message.answer(
        "📂 Bir kategori seç:",
        reply_markup=categories_keyboard(data, prefix="cat")
    )

@dp.message(F.text == "⚙️ Admin Paneli")
async def admin_panel(message: types.Message, state: FSMContext):
    await state.clear()
    if not is_admin(message.from_user.id):
        await message.answer("❌ Bu alana erişim yetkiniz yok.")
        return
    await message.answer("⚙️ Admin Paneli'ne hoş geldin:", reply_markup=admin_panel_keyboard())

@dp.message(F.text == "🔙 Ana Menüye Dön")
async def back_to_main(message: types.Message, state: FSMContext):
    await state.clear()
    await message.answer("Ana menü:", reply_markup=main_menu_keyboard(message.from_user.id))

# ── Callback: Kategori seç ───────────────────────────────────────────────────
@dp.callback_query(F.data.startswith("cat:"))
async def category_selected(callback: types.CallbackQuery):
    cat_name = callback.data.split(":", 1)[1]
    data = load_data()
    media_list = data["categories"].get(cat_name, {}).get("media", [])
    if not media_list:
        await callback.answer("Bu kategoride henüz dosya yok.", show_alert=True)
        return
    await callback.message.edit_text(
        f"📂 *{cat_name}* — {len(media_list)} dosya\nHangi dosyayı görmek istersin?",
        parse_mode="Markdown",
        reply_markup=media_list_keyboard(cat_name, media_list)
    )

@dp.callback_query(F.data == "back_cats")
async def back_to_categories(callback: types.CallbackQuery):
    data = load_data()
    await callback.message.edit_text(
        "📂 Bir kategori seç:",
        reply_markup=categories_keyboard(data, prefix="cat")
    )

@dp.callback_query(F.data == "none")
async def none_callback(callback: types.CallbackQuery):
    await callback.answer("Henüz içerik yok.", show_alert=True)

# ── Callback: Dosya gönder ───────────────────────────────────────────────────
@dp.callback_query(F.data.startswith("send:"))
async def send_media(callback: types.CallbackQuery):
    _, cat_name, idx_str = callback.data.split(":", 2)
    idx = int(idx_str)
    data = load_data()
    media_list = data["categories"].get(cat_name, {}).get("media", [])
    if idx >= len(media_list):
        await callback.answer("Dosya bulunamadı.", show_alert=True)
        return
    media = media_list[idx]
    file_id = media["file_id"]
    caption = media.get("label", "")
    media_type = media["type"]
    try:
        if media_type == "photo":
            await callback.message.answer_photo(file_id, caption=caption)
        elif media_type == "video":
            await callback.message.answer_video(file_id, caption=caption)
        elif media_type == "document":
            await callback.message.answer_document(file_id, caption=caption)
        elif media_type == "audio":
            await callback.message.answer_audio(file_id, caption=caption)
        elif media_type == "animation":
            await callback.message.answer_animation(file_id, caption=caption)
        await callback.answer("✅ Gönderildi!")
    except Exception as e:
        logger.error(f"Dosya gönderilemedi: {e}")
        await callback.answer("❌ Dosya gönderilemedi.", show_alert=True)

# ── Admin: Yeni Kategori ─────────────────────────────────────────────────────
@dp.message(F.text == "➕ Yeni Kategori Ekle")
async def add_category_start(message: types.Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return
    await state.set_state(AdminStates.waiting_category_name)
    await message.answer("📝 Yeni kategorinin adını yaz:\n\n/iptal — iptal etmek için")

@dp.message(AdminStates.waiting_category_name)
async def add_category_name(message: types.Message, state: FSMContext):
    if message.text == "/iptal":
        await state.clear()
        await message.answer("İptal edildi.", reply_markup=admin_panel_keyboard())
        return
    cat_name = message.text.strip()
    data = load_data()
    if cat_name in data["categories"]:
        await message.answer("⚠️ Bu isimde bir kategori zaten var. Başka bir isim dene:")
        return
    data["categories"][cat_name] = {"media": []}
    save_data(data)
    await state.clear()
    await message.answer(f"✅ *{cat_name}* kategorisi oluşturuldu!", parse_mode="Markdown",
                         reply_markup=admin_panel_keyboard())

# ── Admin: Medya Yükle ───────────────────────────────────────────────────────
@dp.message(F.text == "📤 Kategoriye Medya Yükle")
async def upload_media_start(message: types.Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return
    data = load_data()
    if not data["categories"]:
        await message.answer("❌ Önce bir kategori oluştur!")
        return
    await message.answer(
        "📂 Medyayı hangi kategoriye yüklemek istersin?",
        reply_markup=categories_keyboard(data, prefix="upload")
    )

@dp.callback_query(F.data.startswith("upload:"))
async def upload_category_selected(callback: types.CallbackQuery, state: FSMContext):
    cat_name = callback.data.split(":", 1)[1]
    await state.update_data(upload_cat=cat_name)
    await state.set_state(AdminStates.waiting_media)
    await callback.message.answer(
        f"📤 *{cat_name}* kategorisine yüklemek istediğin dosyaları gönder.\n\n"
        "📸 Fotoğraf, 🎬 Video, 📄 Belge, 🎵 Ses, 🎞️ GIF desteklenir.\n\n"
        "Dosyayla birlikte açıklama yazarsan etiket olarak kaydedilir.\n\n"
        "/bitti — yüklemeyi bitirmek için",
        parse_mode="Markdown"
    )
    await callback.answer()

@dp.message(AdminStates.waiting_media)
async def receive_media(message: types.Message, state: FSMContext):
    if message.text == "/bitti" or message.text == "/iptal":
        await state.clear()
        await message.answer("✅ Yükleme tamamlandı.", reply_markup=admin_panel_keyboard())
        return

    data_state = await state.get_data()
    cat_name = data_state.get("upload_cat")
    data = load_data()

    media_entry = None
    caption = message.caption or message.text or ""

    if message.photo:
        file_id = message.photo[-1].file_id
        media_entry = {"type": "photo", "file_id": file_id, "label": caption or "Fotoğraf"}
    elif message.video:
        file_id = message.video.file_id
        media_entry = {"type": "video", "file_id": file_id, "label": caption or "Video"}
    elif message.document:
        file_id = message.document.file_id
        name = message.document.file_name or "Belge"
        media_entry = {"type": "document", "file_id": file_id, "label": caption or name}
    elif message.audio:
        file_id = message.audio.file_id
        media_entry = {"type": "audio", "file_id": file_id, "label": caption or "Ses"}
    elif message.animation:
        file_id = message.animation.file_id
        media_entry = {"type": "animation", "file_id": file_id, "label": caption or "GIF"}
    else:
        await message.answer("⚠️ Desteklenmeyen dosya tipi. Fotoğraf, video, belge veya ses gönder.")
        return

    data["categories"][cat_name]["media"].append(media_entry)
    save_data(data)
    count = len(data["categories"][cat_name]["media"])
    await message.answer(f"✅ Kaydedildi! ({count}. dosya)\n\nDevam gönder ya da /bitti yaz.")

# ── Admin: Kategori Sil ──────────────────────────────────────────────────────
@dp.message(F.text == "🗑️ Kategori Sil")
async def delete_category_start(message: types.Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return
    data = load_data()
    if not data["categories"]:
        await message.answer("❌ Silinecek kategori yok.")
        return
    await message.answer(
        "🗑️ Hangi kategoriyi silmek istersin?",
        reply_markup=categories_keyboard(data, prefix="del")
    )

@dp.callback_query(F.data.startswith("del:"))
async def delete_category_confirm(callback: types.CallbackQuery, state: FSMContext):
    cat_name = callback.data.split(":", 1)[1]
    confirm_kb = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="✅ Evet, sil", callback_data=f"delconfirm:{cat_name}"),
            InlineKeyboardButton(text="❌ İptal", callback_data="delcancel")
        ]
    ])
    await callback.message.edit_text(
        f"⚠️ *{cat_name}* kategorisini ve içindeki tüm dosyaları silmek istediğinden emin misin?",
        parse_mode="Markdown",
        reply_markup=confirm_kb
    )

@dp.callback_query(F.data.startswith("delconfirm:"))
async def delete_category_do(callback: types.CallbackQuery):
    cat_name = callback.data.split(":", 1)[1]
    data = load_data()
    if cat_name in data["categories"]:
        del data["categories"][cat_name]
        save_data(data)
        await callback.message.edit_text(f"✅ *{cat_name}* silindi.", parse_mode="Markdown")
    else:
        await callback.message.edit_text("❌ Kategori bulunamadı.")

@dp.callback_query(F.data == "delcancel")
async def delete_cancel(callback: types.CallbackQuery):
    await callback.message.edit_text("İptal edildi.")

# ── Admin: Kategori Yeniden Adlandır ────────────────────────────────────────
@dp.message(F.text == "✏️ Kategori Adı Değiştir")
async def rename_start(message: types.Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return
    data = load_data()
    if not data["categories"]:
        await message.answer("❌ Kategori yok.")
        return
    await message.answer("✏️ Adını değiştirmek istediğin kategoriyi seç:",
                         reply_markup=categories_keyboard(data, prefix="rename"))

@dp.callback_query(F.data.startswith("rename:"))
async def rename_old_selected(callback: types.CallbackQuery, state: FSMContext):
    cat_name = callback.data.split(":", 1)[1]
    await state.update_data(rename_old=cat_name)
    await state.set_state(AdminStates.waiting_rename_new)
    await callback.message.answer(f"✏️ *{cat_name}* için yeni adı yaz:", parse_mode="Markdown")
    await callback.answer()

@dp.message(AdminStates.waiting_rename_new)
async def rename_do(message: types.Message, state: FSMContext):
    new_name = message.text.strip()
    data_state = await state.get_data()
    old_name = data_state.get("rename_old")
    data = load_data()
    if new_name in data["categories"]:
        await message.answer("⚠️ Bu isim zaten mevcut. Başka bir isim yaz:")
        return
    data["categories"][new_name] = data["categories"].pop(old_name)
    save_data(data)
    await state.clear()
    await message.answer(f"✅ *{old_name}* → *{new_name}* olarak değiştirildi.",
                         parse_mode="Markdown", reply_markup=admin_panel_keyboard())

# ── Admin: İstatistikler ─────────────────────────────────────────────────────
@dp.message(F.text == "📊 İstatistikler")
async def statistics(message: types.Message):
    if not is_admin(message.from_user.id):
        return
    data = load_data()
    cats = data.get("categories", {})
    total_media = sum(len(v.get("media", [])) for v in cats.values())
    lines = [f"📊 *İstatistikler*\n",
             f"📂 Toplam kategori: {len(cats)}",
             f"📁 Toplam dosya: {total_media}\n"]
    for cat, val in cats.items():
        cnt = len(val.get("media", []))
        lines.append(f"  • {cat}: {cnt} dosya")
    await message.answer("\n".join(lines), parse_mode="Markdown")

# ── /iptal komutu ────────────────────────────────────────────────────────────
@dp.message(Command("iptal"))
async def cancel_command(message: types.Message, state: FSMContext):
    await state.clear()
    await message.answer("İptal edildi.", reply_markup=main_menu_keyboard(message.from_user.id))

# ── Ana ──────────────────────────────────────────────────────────────────────
async def main():
    logger.info("Bot başlıyor...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
