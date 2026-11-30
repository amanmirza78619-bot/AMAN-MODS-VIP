AMAN MODS VIP - 24 HOUR KEY WEBSITE

1) GitHub repository ke root mein app.py, requirements.txt, Procfile rakhein.
2) templates naam ka folder hona chahiye; uske andar index.html, login.html, admin.html.
3) static naam ka folder hona chahiye; uske andar style.css.
4) Render Environment Variables:
   ADMIN_PASSWORD = apna naya strong admin password
   FLASK_SECRET = koi lamba random secret
5) Build command: pip install -r requirements.txt
6) Start command: gunicorn app:app

IMPORTANT:
- Yeh website standalone key manager hai. APK mein server-side verification jode bina APK key check nahi karega.
- Render Free service idle hone par sleep kar sakti hai.
- Free instance par local SQLite data persistent nahi hota; production use ke liye persistent database/storage configure karein.
- Admin password ko public ya chat mein share na karein.
