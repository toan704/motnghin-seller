"""Dat mat khau test cho khach demo de sweep dang nhap duoc. Dung: DATA_DIR=/tmp/x python3 ai/kit/mkcustomer.py [user] [pw]"""
import os, sys, sqlite3, glob
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'backend'))
from app.core import security as auth
u = sys.argv[1] if len(sys.argv) > 1 else 'mau_thuhang'; pw = sys.argv[2] if len(sys.argv) > 2 else 'test1234'
db = glob.glob(os.path.join(os.environ.get('DATA_DIR', 'data'), '*.db'))[0]
c = sqlite3.connect(db); c.execute('UPDATE users SET pass_hash=?, pass_plain=? WHERE username=?', (auth.hash_password(pw), pw, u)); c.commit(); print('ok', c.total_changes)
