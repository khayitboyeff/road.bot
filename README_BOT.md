# CyberRoadmap to‘lov boti

1. Root `.env` fayliga `TG_BOT_TOKEN`, `ADMIN_TG_ID`, `BOT_API_SECRET` va `API_BASE_URL` ni yozing.
2. Kutubxonalarni o‘rnating: `pip install -r requirements.txt`.
3. Backendni ishga tushiring: `python fastapi_backend/run.py`.
4. Boshqa terminalda botni ishga tushiring: `python bot/payment_bot.py`.

Bot faqat `ADMIN_TG_ID` egasining `✅ Faollashtirish` yoki `❌ Rad etish` tugmalarini qabul qiladi. Telegram botga avval `/start` yuboring.
