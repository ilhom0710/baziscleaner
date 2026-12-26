# BazisCleaner Bot

Hamma foydalana oladigan ochiq Telegram bot: `.b3d`, `.fr3d`, `.f3d` faylni qabul qilib, tozalangan faylni **asl nomi bilan** qaytaradi.

## Tozalash logikasi

Real `original -> healed` juftligining baytma-bayt diffi asosida:

- BZ85 konteyner ichidagi zlib oqimlari topiladi va ochiladi.
- Litsenziya/"pirat" marker maydonlari (`AppVersion`, `HardwareKey`, `DateTimeLastSaved`) nomlari bo‘sh joy bilan almashtiriladi (struktura va uzunlik saqlanadi).
- Oqim qayta siqilib, fayl yig‘iladi.

`cleaner.py` dagi `MARKER_NAMES` ro‘yxatiga yangi marker nomlarini qo‘shish mumkin.

> "Haqiqiy shifrlashni yechish" (parolli fayllar) alohida algoritm — buning uchun oldin/keyin namuna kerak.

## Doimiy, tekin ishlatish (hamma uchun)

### Variant A — Render Free + Webhook (karta talab qilmaydi) ✅

1. Papkani GitHub’ga yuklang (`.env`, `.venv`, `tmp` kirmaydi — `.gitignore` bor).
2. https://render.com → **New → Web Service** → repositoriyani ulang. `render.yaml` avtomatik o‘qiladi (Free plan, `uvicorn webhook_app:app`).
3. **Environment** bo‘limiga:
   - `BOT_TOKEN` =BotFather bergan token
   - `WEBHOOK_SECRET` = ixtiyoriy maxfiy satr (masalan `bazis2026secret`)
4. Deploy tugallangach, `webhook_app.py` o‘zi webhookni ro‘yxatdan o‘tkazadi: `https://<xizmat-nomi>.onrender.com/webhook`.

Kompyuter o‘chib tursa ham ishlaydi. 15 daqiqa xabarsiz qolsa uxlaydi; keyingi xabar uni ~1 daqiqada uyg‘otadi (Telegram xabarlari 24 soatgacha saqlanadi, yo‘qolmaydi).

### Variant B — Oracle Cloud Always Free VM (24/7, kechikishsiz)

Ro‘yxatdan o‘tishda bank kartasi talab qilinadi (shaxsni tasdiqlash uchun; VM doimiy bepul):
- Ampere A1 ARM: 2 OCPU / 12 GB RAM, yoki
- 2 × AMD E2.1.Micro: 1/8 OCPU / 1 GB

Ubuntu VM yaratib, loyihani ko‘chiring va ishga tushiring:
```bash
bash deploy_oracle.sh
```
Bu `baziscleaner` systemd servisini yaratadi (crash bo‘lsa o‘zi qayta ishga tushadi). Loglar: `journalctl -u baziscleaner -f`.

> ⚠️ Oracle 7 kun davomida CPU < 20%, tarmoq < 20% (ARM da xotira < 20%) bo‘lsa, bepul VM’ni o‘chirishi mumkin.

### Guruhda ishlashi uchun

@BotFather → `/setprivacy` → botni tanlang → **Disable**. Shunda bot guruhda yuborilgan fayllarni ham ko‘radi.

## Lokal ishga tushirish (kompyuter o‘chiq bo‘lsa to‘xtaydi)

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

`.env`:
```env
BOT_TOKEN=vaash_token
MAX_FILE_MB=15
WORK_DIR=./tmp
```

Ishga tushirish: `start_local.bat` yoki `python bot.py`.
`bot.py` avval `delete_webhook()` chaqiradi, shuning uchun hostingdan lokalga qaytish muammosiz.

Lokal fayl testi (Telegramsiz):
```powershell
python run_clean.py "C:\path\to\file.b3d"
```

## Fayllar

| Fayl | Vazifa |
|---|---|
| `cleaner.py` | Asosiy BZ85/zlib tozalash logikasi |
| `handlers.py` | Telegram handlerlar, limitlar, parallel so‘rovlar, dedupe |
| `bot.py` | Lokal/VPS polling rejimi |
| `webhook_app.py` | Render/Cloud Run uchun FastAPI webhook server |
| `config.py`, `.env.example` | Sozlamalar |
| `render.yaml`, `Procfile`, `Dockerfile` | Hosting konfiguratsiyalari |
| `deploy_oracle.sh` | Oracle Always Free VM uchun systemd o‘rnatuvchi |
| `start_local.bat` | Windows’da lokal start |
| `run_clean.py` | CLI test |
