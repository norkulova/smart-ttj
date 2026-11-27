# Administrator raqamini kiritish: python setup_admin.py +998901234567
import sys, sqlite3
from app import DB, norm
ph = norm(sys.argv[1] if len(sys.argv) > 1 else input("Administrator telefon raqami (+998...): "))
c = sqlite3.connect(DB)
if c.execute("select 1 from users where role='administrator'").fetchone():
    c.execute("update users set phone=?, approved=1 where role='administrator'", (ph,))
else:
    c.execute("insert into users(name,phone,role,approved) values('Administrator',?,'administrator',1)", (ph,))
c.commit(); print("Administrator raqami saqlandi:", ph)
