# Telegram bot: raqamni ulashadi -> ariza (tasdiq kutadi) yoki akkaunt ulanadi. Ishga tushirish: python bot.py
import os, re, json, sqlite3, time, urllib.request, urllib.parse
BASE = os.path.dirname(os.path.abspath(__file__)); DB = os.path.join(BASE, "ttj.db")
if os.path.exists(os.path.join(BASE, ".env")):
    for l in open(os.path.join(BASE, ".env"), encoding="utf-8"):
        if "=" in l and not l.startswith("#"):
            k, v = l.strip().split("=", 1); os.environ.setdefault(k, v)
API = f"https://api.telegram.org/bot{os.environ['BOT_TOKEN']}/"
def call(m, **p): return json.load(urllib.request.urlopen(API + m, urllib.parse.urlencode(p).encode(), timeout=60))
def say(cid, text, **k): call("sendMessage", chat_id=cid, text=text, **k)

def contact(m, c):
    ph, cid = "+" + re.sub(r"\D", "", c["phone_number"]), m["chat"]["id"]
    db = sqlite3.connect(DB); db.row_factory = sqlite3.Row
    u = db.execute("select * from users where phone=?", (ph,)).fetchone()
    if u:
        db.execute("update users set chat_id=? where id=?", (cid, u["id"]))
        say(cid, "Ulandi ✅ Endi kodlar shu yerga keladi." if u["approved"] else "Arizangiz administrator tasdiqlashini kutmoqda ⏳")
    else:
        name = " ".join(filter(None, [m["from"].get("first_name"), m["from"].get("last_name")])) or ph
        db.execute("insert into users(name,phone,role,chat_id,approved) values(?,?,'user',?,0)", (name, ph, cid))
        say(cid, "Arizangiz qabul qilindi ⏳ Administrator tasdiqlagach xabar keladi.")
        a = db.execute("select chat_id from users where role='administrator' and chat_id is not null").fetchone()
        if a: say(a["chat_id"], f"Yangi ariza: {name} ({ph}). Saytdagi «Foydalanuvchilar» bo‘limida tasdiqlang.")
    db.commit(); db.close()

off = 0
while True:
    try:
        for up in call("getUpdates", offset=off, timeout=30)["result"]:
            off = up["update_id"] + 1; m = up.get("message") or {}
            if not m.get("chat"): continue
            c = m.get("contact")
            if c and c.get("user_id") == m["from"]["id"]: contact(m, c)
            else:
                kb = {"keyboard": [[{"text": "📱 Raqamni yuborish", "request_contact": True}]], "resize_keyboard": True}
                say(m["chat"]["id"], "Hisobni ulash uchun pastdagi tugma orqali raqamingizni yuboring.", reply_markup=json.dumps(kb))
    except Exception as e:
        print("xato:", e); time.sleep(3)
