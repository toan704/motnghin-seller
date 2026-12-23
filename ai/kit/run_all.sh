#!/bin/bash
# Chay toan bo cong kiem tra giao dien + luong. Can server chay o port 8096 voi DATA_DIR rieng:
#   DATA_DIR=/tmp/x DEMO_MODE=1 python3 -m uvicorn server:app --app-dir backend --port 8096 &
#   DATA_DIR=/tmp/x python3 ai/kit/mkcustomer.py mau_thuhang   (lam voi moi khach dung trong sup_flow)
cd "$(dirname "$0")/../.." || exit 1
python3 ai/kit/lint.py . | tail -1
for c in sweep_customer sweep_guest; do python3 ai/kit/sweep.py --config ai/kit/$c.json | tail -1; done
python3 ai/kit/sup_flow.py | tail -1
python3 ai/kit/war_flow.py | tail -1
python3 ai/kit/guest_fold.py | tail -1
python3 ai/kit/guest_landing.py | tail -1
python3 ai/kit/notif_flow.py | tail -1
for t in ui_matrix strict_check uipro_audit realtime reply_hover; do [ -f ai/kit/$t.py ] && python3 ai/kit/$t.py | tail -1; done
python3 ai/kit/popup_stable.py --strict | tail -1
for r in adm cust guest; do python3 ai/kit/crawl.py --role $r --vp 390 --clicks 4 --strict | tail -1; done
python3 ai/kit/shoot.py --strict --out /tmp/motnghin_shots
python3 ai/kit/stress.py --strict | tail -3
