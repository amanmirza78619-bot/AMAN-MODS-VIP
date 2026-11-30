AMAN MODS VIP - KEY SERVER
==========================

Is package mein:
- Public key website: /
- User key generation: 1, 7, 30, 90 days
- APK verification API: POST /api/verify  JSON: {"key":"AMAN-XXXX-XXXX-XXXX"}
- Admin login: /admin/login
- Admin can view recent keys and revoke keys
- Health check: /health

IMPORTANT:
1. Ye source package hai; abhi internet par host nahi hua hai.
2. APK mein verify API integrate karna hoga. Sirf APK file hone se server verification apne aap nahi judta.
3. Public deployment ke liye hosting account chahiye. Railway par deploy karte waqt:
   - Is folder ko GitHub repository mein upload karein.
   - Railway mein GitHub repo se new project deploy karein.
   - Variables set karein:
       ADMIN_PASSWORD = apna lamba, unique admin password
       FLASK_SECRET = ek lambi random secret string
       DATABASE_PATH = /data/keys.db
   - Railway service mein Volume add karein aur mount path /data rakhein.
   - Deploy ke baad Railway ka HTTPS domain kholen.
4. ADMIN_PASSWORD ya FLASK_SECRET kisi ko/Telegram par share na karein.
5. Free hosting plan par persistent volume/usage limits ho sakti hain; provider ki current terms check karein.
6. Server-side verification ke liye APK ko internet connection chahiye.

API:
POST https://YOUR-DOMAIN/api/verify
Content-Type: application/json
Body: {"key":"AMAN-XXXX-XXXX-XXXX"}
Response valid key: {"valid":true,"expires_at":"...","message":"Key active"}
Invalid/expired/revoked key: {"valid":false,"message":"..."}

Local test (Termux):
pkg update -y
pkg install python -y
pip install -r requirements.txt
export ADMIN_PASSWORD='apna-unique-password'
export FLASK_SECRET='apni-random-secret-string'
python app.py
Open http://127.0.0.1:5000

NOTE:
- Website user-generated keys ko 1 hour mein per network 5 tak limit karti hai (basic protection).
- Production mein hosting/WAF level rate limit, monitoring, backups, HTTPS, aur database security zaroor configure karein.
- This starter is not tamper-proof licensing. APK client-side checks can be patched; do not store secrets in APK.
