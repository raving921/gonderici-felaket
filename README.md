# 📦 Telegram Medya Botu

Kategorili fotoğraf & video paylaşım botu. Admin medya yükler, kullanıcılar düğmeyle alır.

---

## 🚀 Kurulum (Railway)

### 1. Bot Token Al
1. Telegram'da [@BotFather](https://t.me/BotFather) 'a git
2. `/newbot` yaz → bot adını gir
3. Sana verilen **TOKEN'ı** kopyala

### 2. Admin ID'ni Öğren
1. [@userinfobot](https://t.me/userinfobot) 'a `/start` yaz
2. Sana yazan **ID numarasını** kopyala

### 3. GitHub'a Yükle
1. [github.com](https://github.com) → New repository → `telegram-medya-bot`
2. Bu dosyaları yükle:
   - `bot.py`
   - `requirements.txt`
   - `Procfile`
   - `railway.toml`

### 4. Railway'e Deploy Et
1. [railway.app](https://railway.app) → **New Project** → **Deploy from GitHub**
2. Repo'yu seç
3. **Variables** sekmesine git, şunları ekle:

| Key | Value |
|-----|-------|
| `BOT_TOKEN` | BotFather'dan aldığın token |
| `ADMIN_IDS` | Kendi Telegram ID'n (birden fazlaysa virgülle: `123,456`) |

4. **Deploy** butonuna bas ✅

---

## 📱 Kullanım

### Admin Komutları
| Eylem | Nasıl |
|-------|-------|
| Kategori oluştur | ⚙️ Admin Paneli → ➕ Yeni Kategori Ekle |
| Medya yükle | ⚙️ Admin Paneli → 📤 Kategoriye Medya Yükle → kategori seç → dosyaları gönder → /bitti |
| Kategori sil | ⚙️ Admin Paneli → 🗑️ Kategori Sil |
| Adı değiştir | ⚙️ Admin Paneli → ✏️ Kategori Adı Değiştir |
| İstatistik | ⚙️ Admin Paneli → 📊 İstatistikler |

### Kullanıcı Kullanımı
1. `/start` yaz
2. **📁 Dosyalara Göz At** butonuna bas
3. Kategori seç
4. İstediğin dosyaya tıkla → bot gönderir ✅

### Birden Fazla Admin
`ADMIN_IDS` değişkenine virgülle ekle:
```
123456789,987654321
```

---

## ⚠️ Önemli Not
Railway ücretsiz planda **500 saat/ay** çalışır.  
Sürekli çalışması için ücretli plana geç ($5/ay).

---

## 📁 Desteklenen Dosya Tipleri
- 🖼️ Fotoğraf (JPG, PNG...)
- 🎬 Video (MP4...)
- 📄 Belge (PDF, ZIP, vs.)
- 🎵 Ses (MP3, OGG...)
- 🎞️ GIF / Animasyon
