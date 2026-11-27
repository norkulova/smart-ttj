import os, re, time, sqlite3, random, urllib.request, urllib.parse
from functools import wraps
from flask import Flask, g, render_template, request, redirect, session, flash, abort
from werkzeug.security import generate_password_hash, check_password_hash

BASE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(BASE, "ttj.db")
_env = os.path.join(BASE, ".env")
if os.path.exists(_env):
    for _l in open(_env, encoding="utf-8"):
        if "=" in _l and not _l.startswith("#"):
            _k, _v = _l.strip().split("=", 1); os.environ.setdefault(_k, _v)
BOT = os.environ.get("BOT_TOKEN", "")
app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-secret-ozgartiring")

ROLES = {"administrator": "Administrator", "admin": "Admin", "user": "Foydalanuvchi"}
# kalit: (sarlavha, jadval, where, qo'shimcha qiymat, ustunlar)
SECTIONS = {
    "duty":   ("Navbatchilik", "duty", "fined=0", {"fined": 0}, ["member", "date", "room"]),
    "fined":  ("Jarimali navbatchilik", "duty", "fined=1", {"fined": 1}, ["member", "date", "room"]),
    "issues": ("Murojaatlar", "issues", "1=1", {}, ["author", "title", "body", "status"]),
    "events": ("Tadbirlar", "events", "1=1", {}, ["title", "date", "place"]),
    "notes":  ("Bildirishnomalar", "notes", "1=1", {}, ["text", "created"]),
    "users":  ("Foydalanuvchilar", "users", "1=1", {}, ["name", "phone", "username", "role", "approved"]),
}
ADD = {"issues": ["title", "body"], "notes": ["text"],
       "users": ["name", "phone", "username", "role", "password"]}
LABEL = {"member": "A'zo", "date": "Sana", "room": "Xona", "author": "Muallif", "title": "Sarlavha",
         "body": "Matn", "status": "Holati", "place": "Joy", "text": "Xabar", "created": "Vaqt",
         "name": "Ism", "approved": "Holati", "phone": "Telefon", "username": "Login", "role": "Rol", "password": "Parol"}

SCHEMA = """
create table if not exists users(id integer primary key, name text, phone text unique, username text unique,
  pw text, role text default 'user', chat_id text, approved int default 0);
create table if not exists duty(id integer primary key, member text, date text, room text, fined int default 0);
create table if not exists issues(id integer primary key, author text, title text, body text, status text default 'Yangi');
create table if not exists events(id integer primary key, title text, date text, place text);
create table if not exists notes(id integer primary key, text text, created text default current_timestamp);
"""

def db():
    if "db" not in g:
        g.db = sqlite3.connect(DB)
        g.db.row_factory = sqlite3.Row
    return g.db

@app.teardown_appcontext
def close(_):
    d = g.pop("db", None)
    if d: d.close()

def init():
    c = sqlite3.connect(DB); c.executescript(SCHEMA)
    if "approved" not in [r[1] for r in c.execute("pragma table_info(users)")]:
        c.execute("alter table users add column approved int default 0")
    c.commit(); c.close()

def send_tg(chat_id, text):
    if not (BOT and chat_id): return False
    try:
        data = urllib.parse.urlencode({"chat_id": chat_id, "text": text}).encode()
        urllib.request.urlopen(f"https://api.telegram.org/bot{BOT}/sendMessage", data, timeout=8)
        return True
    except Exception:
        return False

def need_login(f):
    @wraps(f)
    def w(*a, **k):
        uid = session.get("uid")
        g.u = db().execute("select * from users where id=?", (uid,)).fetchone() if uid else None
        return f(*a, **k) if g.u else redirect("/login")
    return w

def can_edit(): return g.u["role"] in ("administrator", "admin")
def allowed(sec, write=False):
    if sec not in SECTIONS: return False
    if sec == "users": return g.u["role"] == "administrator"
    if not write: return True
    return can_edit() or sec == "issues"   # foydalanuvchi faqat murojaat yubora oladi

@app.route("/")
def home(): return render_template("home.html")

def norm(p): return "+" + re.sub(r"\D", "", p or "")

@app.context_processor
def ctx(): return {"bot_user": os.environ.get("BOT_USERNAME", "")}

def issue_code(u):
    code = str(random.randint(100000, 999999))
    session.update(pending=u["id"], code=code, exp=time.time() + 300, tries=0)
    if not send_tg(u["chat_id"], f"TTJ kirish kodi: {code}"):
        if BOT: flash("Kod yuborilmadi. Telegram botda /start bosib, raqamingizni ulashing.")
        else: flash(f"Sinov rejimi: kod {code}")

def verify(code):
    session["tries"] = session.get("tries", 0) + 1
    if session["tries"] > 5 or time.time() > session.get("exp", 0): session.pop("pending", None)
    if session.get("pending") and code == session.get("code"):
        session["uid"] = session.pop("pending")
        for k in ("code", "exp", "tries"): session.pop(k, None)
        return True
    return False

@app.route("/login", methods=["GET", "POST"])
def login():
    step = 1
    if request.method == "POST":
        if request.form.get("step") == "phone":
            u = db().execute("select * from users where phone=? and role='user'", (norm(request.form["phone"]),)).fetchone()
            if not u: flash("Bu raqam topilmadi. Avval Telegram botga raqamingizni yuboring.")
            elif not u["approved"]: flash("Arizangiz hali tasdiqlanmagan. Administrator tasdiqlashini kuting.")
            else: issue_code(u); step = 3
        elif verify(request.form.get("code", "")): return redirect("/panel")
        else: flash("Kod noto'g'ri yoki muddati o'tgan"); step = 3
    return render_template("auth.html", step=step, admin=False, m="")

@app.route("/admin", methods=["GET", "POST"])
def admin():
    m, step, d = request.values.get("m", "phone"), 1, db()
    if request.method == "POST":
        s = request.form.get("step")
        if s == "pw":
            u = d.execute("select * from users where username=? and role='admin' and pw is not null", (request.form["username"].strip(),)).fetchone()
            if u and check_password_hash(u["pw"], request.form["password"]):
                session.clear(); session["uid"] = u["id"]; return redirect("/panel")
            flash("Login yoki parol noto'g'ri")
        elif s == "aphone":
            u = d.execute("select * from users where phone=? and role='administrator'", (norm(request.form["phone"]),)).fetchone()
            if u: issue_code(u); step = 3
            else: flash("Bu raqam administrator sifatida ro'yxatda yo'q")
        elif verify(request.form.get("code", "")): return redirect("/panel")
        else: flash("Kod noto'g'ri yoki muddati o'tgan"); step = 3
    return render_template("auth.html", admin=True, m=m, step=step)

@app.route("/logout")
def logout():
    session.clear(); return redirect("/")

@app.route("/panel")
@app.route("/panel/<sec>")
@need_login
def panel(sec="home"):
    d = db(); ctx = dict(u=g.u, sec=sec, ROLES=ROLES, S=SECTIONS, L=LABEL, edit=can_edit())
    if sec == "home":
        ctx["stats"] = {k: d.execute(f"select count(*) from {v[1]} where {v[2]}").fetchone()[0]
                        for k, v in SECTIONS.items() if allowed(k)}
        ctx["notes"] = d.execute("select * from notes order by id desc limit 4").fetchall()
        ctx["mine"] = d.execute("select * from duty where member=? and fined=0 order by date limit 1",
                                (g.u["name"],)).fetchone()
    else:
        if not allowed(sec): abort(404)
        _, tab, w, _, cols = SECTIONS[sec]
        q, args = f"select * from {tab} where {w}", ()
        if sec == "issues" and g.u["role"] == "user":
            q += " and author=?"; args = (g.u["name"],)
        ctx.update(rows=d.execute(q + " order by id desc", args).fetchall(), cols=cols,
                   add=ADD.get(sec, cols) if allowed(sec, True) else [])
    return render_template("panel.html", **ctx)

@app.post("/panel/<sec>/add")
@need_login
def add(sec):
    if not allowed(sec, True): abort(403)
    _, tab, _, extra, cols = SECTIONS[sec]
    data = {k: request.form.get(k, "").strip() for k in ADD.get(sec, cols)}
    data.update(extra)
    if sec == "issues": data["author"] = g.u["name"]
    if sec == "users":
        pw = data.pop("password")
        data["role"] = data["role"] if data["role"] in ("user", "admin") else "user"
        data["username"] = data["username"] or None; data["phone"] = norm(data["phone"]) if data["phone"] else None
        if data["role"] == "admin" and not (data["username"] and pw):
            flash("Admin uchun login va parol kiriting"); return redirect("/panel/users")
        data["pw"] = generate_password_hash(pw) if pw else None; data["approved"] = 1
    try:
        db().execute(f"insert into {tab}({','.join(data)}) values({','.join('?' * len(data))})", list(data.values()))
        db().commit()
    except sqlite3.IntegrityError:
        flash("Bunday telefon yoki login allaqachon bor")
    return redirect(f"/panel/{sec}")

@app.post("/panel/<sec>/del/<int:i>")
@need_login
def rm(sec, i):
    if not (allowed(sec, True) and can_edit()): abort(403)
    if sec == "users" and i == g.u["id"]:
        flash("O'zingizni o'chira olmaysiz"); return redirect("/panel/users")
    db().execute(f"delete from {SECTIONS[sec][1]} where id=?", (i,)); db().commit()
    return redirect(f"/panel/{sec}")

@app.post("/panel/issues/<int:i>/status")
@need_login
def status(i):
    if not can_edit(): abort(403)
    db().execute("update issues set status=? where id=?", (request.form["status"], i)); db().commit()
    return redirect("/panel/issues")

@app.post("/panel/users/<int:i>/approve")
@need_login
def approve(i):
    if g.u["role"] != "administrator": abort(403)
    u = db().execute("select * from users where id=?", (i,)).fetchone()
    if u:
        db().execute("update users set approved=1 where id=?", (i,)); db().commit()
        send_tg(u["chat_id"], "✅ Arizangiz tasdiqlandi. Endi saytga kirishingiz mumkin.")
    return redirect("/panel/users")

init()
if __name__ == "__main__":
    app.run()
