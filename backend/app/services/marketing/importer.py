"""Nhập email vào kho: dán chữ, CSV hoặc Excel. Chỉ lấy địa chỉ email, tự bỏ trùng và sai định dạng."""

import base64
import csv
import io
from typing import Any, Dict, List

from app.core.errors import BizError
from app.services.marketing import dedup, lots

MAX_BYTES = 15 * 1024 * 1024
MAX_ROWS = 200_000


def _decode(b: bytes) -> str:
    for enc in ("utf-8-sig", "utf-16", "cp1258", "cp1252"):
        try:
            return b.decode(enc)
        except (UnicodeDecodeError, UnicodeError):
            continue
    return b.decode("utf-8", "replace")


def _table(table: List[List[str]]) -> List[str]:
    """Mỗi dòng một email. Ô có @ mà không đúng dạng thì vẫn giữ để báo số dòng sai."""
    out = []
    for r in table:
        cells = [str(x or "") for x in r]
        found = dedup.extract_emails(" ".join(cells))
        out += found or [c.strip() for c in cells if "@" in c][:1]
    return out


def _csv(raw: bytes) -> List[List[str]]:
    text = _decode(raw)
    try:
        dialect: Any = csv.Sniffer().sniff(text[:4096], delimiters=",;\t|")
    except csv.Error:
        dialect = csv.excel
    return list(csv.reader(io.StringIO(text), dialect))


def _xlsx(raw: bytes) -> List[List[str]]:
    try:
        from openpyxl import load_workbook
    except ImportError as e:
        raise BizError(400, "Máy chủ chưa đọc được Excel. Lưu file thành CSV rồi nhập lại") from e
    try:
        wb = load_workbook(io.BytesIO(raw), read_only=True, data_only=True)
        return [["" if v is None else str(v) for v in r] for ws in wb.worksheets for r in ws.iter_rows(values_only=True)]
    except Exception as e:
        raise BizError(400, "Không đọc được file Excel này") from e


def _text(text: str) -> List[str]:
    out = []
    for w in dedup.deobfuscate(text).replace(",", "\n").replace(";", "\n").splitlines():
        found = dedup.extract_emails(w)
        out += found or ([w.strip()] if "@" in w else [])
    return out


def read_file(d: Dict[str, Any]) -> List[List[str]]:
    try:
        raw = base64.b64decode(str(d.get("data_b64") or ""))
    except ValueError as e:
        raise BizError(400, "File không đọc được") from e
    if not raw or len(raw) > MAX_BYTES:
        raise BizError(400, "File trống hoặc lớn hơn 15 MB")
    return _xlsx(raw) if str(d.get("filename") or "").lower().endswith(".xlsx") else _csv(raw)


def dump(rows: List[List[Any]], kind: str) -> bytes:
    if kind != "xlsx":
        b = io.StringIO()
        csv.writer(b).writerows(rows)
        return b.getvalue().encode("utf-8-sig")
    try:
        from openpyxl import Workbook
    except ImportError as e:
        raise BizError(400, "Máy chủ chưa ghi được Excel, hãy tải bản CSV") from e
    wb = Workbook()
    ws = wb.active
    for y, r in enumerate(rows, 1):
        for x, v in enumerate(r, 1):
            c = ws.cell(y, x, v)
            if isinstance(v, str):
                c.data_type = "s"  # mật khẩu mở đầu bằng dấu = vẫn là chữ, không thành công thức
    for x in range(1, len(rows[0]) + 1):
        ws.column_dimensions[ws.cell(1, x).column_letter].width = 28
    ws.freeze_panes = "A2"
    b2 = io.BytesIO()
    wb.save(b2)
    return b2.getvalue()


def emails(d: Dict[str, Any]) -> List[str]:
    """Mọi địa chỉ trong chữ dán vào hoặc trong file, còn cả dòng trùng và dòng sai để báo số."""
    return _table(read_file(d)) if d.get("filename") else _text(str(d.get("text") or "")[:MAX_BYTES])


def run(d: Dict[str, Any], actor: str) -> Dict[str, Any]:
    name = str(d.get("filename") or "").strip()[:200]
    rows = emails(d)
    if not rows:
        raise BizError(400, "Không thấy địa chỉ email nào")
    if len(rows) > MAX_ROWS:
        raise BizError(400, "Tối đa 200.000 email mỗi lần nhập")
    return dedup.import_rows([{"email": e} for e in rows], source_type="manual_csv" if name else "manual_text", source_name=name, actor=actor, lot_id=lots.get_or_make(d.get("lot"), actor))
