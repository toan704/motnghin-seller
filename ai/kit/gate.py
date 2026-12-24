#!/usr/bin/env python3
"""Một lệnh kiểm duy nhất, chạy lần lượt, chỉ in chỗ sai.
  python3 ai/kit/gate.py         nhanh, khoảng 4 phút, sau mỗi lần sửa
  python3 ai/kit/gate.py --full  đủ bộ, trước khi giao
Cần máy chủ thử chạy sẵn (BASE, mặc định http://127.0.0.1:8090) với DATA_DIR riêng."""
import os, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
R = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')); P = sys.executable; K = 'ai/kit/'
FAST = [('lint', [P, K + 'lint.py', '.']), ('pytest', [P, '-m', 'pytest', '-q', '-p', 'no:cacheprovider']), ('nguoi dung', [P, K + 'user_view.py']), ('thang hang', [P, K + 'align_check.py'])]
FULL = [('luong ux', [P, K + 'ux_flow.py']), ('loi chung', [P, K + 'core_check.py']), ('trang thai', [P, K + 'state_check.py']), ('popup', [P, K + 'popup_stable.py', '--strict']), ('truy cap', [P, K + 'uipro_audit.py', '--strict']), ('san pham', [P, K + 'catalog_flow.py']), ('chu du an', [P, K + 'owner_check.py']), ('cuon trong bang', [P, K + 'scroll_check.py']), ('mat nguoi dung', [P, K + 'eye_check.py']), ('toc do', [P, K + 'speed_check.py']), ('quet', [P, K + 'sweep.py'])]
def run(x):
    t = time.time(); r = subprocess.run(x[1], cwd=R, capture_output=True, text=True, env={**os.environ, 'BASE': os.environ.get('BASE', 'http://127.0.0.1:8090')}); L = (r.stdout + r.stderr).strip().split('\n')
    return x[0], r.returncode, time.time() - t, [l for l in L if any(k in l for k in ('SAI', 'FAIL', 'ERROR', 'Error'))][:12], L[-1][:160]
bad = 0
with ThreadPoolExecutor(1) as ex:
    for n, c, s, l, last in ex.map(run, FAST + (FULL if '--full' in sys.argv else [])):
        bad += bool(c); print(f"{'SAI' if c else 'dat'}  {n:11}{s:5.0f}s  {last}"); [print('      ', x[:240]) for x in l if c]
sys.exit(bool(bad))
