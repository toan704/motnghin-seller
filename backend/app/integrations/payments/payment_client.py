import base64
import io
import re
from typing import Any, Dict

import httpx
import qrcode
from qrcode.image.svg import SvgPathImage


def _tlv(tag: str, value: str) -> str:
    return f"{tag}{len(value):02d}{value}"


def _crc16(data: str) -> str:
    crc = 0xFFFF
    for byte in data.encode():
        crc ^= byte << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021 if crc & 0x8000 else crc << 1) & 0xFFFF
    return f"{crc:04X}"


def build_qr_payload(bank_bin: str, account_no: str, amount: int, add_info: str) -> str:
    receiver = _tlv("00", bank_bin) + _tlv("01", account_no)
    merchant = _tlv("00", "A000000727") + _tlv("01", receiver) + _tlv("02", "QRIBFTTA")
    body = (
        _tlv("00", "01")
        + _tlv("01", "12" if amount else "11")
        + _tlv("38", merchant)
        + _tlv("53", "704")
        + (_tlv("54", str(int(amount))) if amount else "")
        + _tlv("58", "VN")
        + _tlv("62", _tlv("08", add_info[:25]))
        + "6304"
    )
    return body + _crc16(body)


def qr_data_uri(payload: str) -> str:
    qr = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M, border=2, image_factory=SvgPathImage)
    qr.add_data(payload)
    buf = io.BytesIO()
    qr.make_image().save(buf)
    svg = buf.getvalue().decode()
    svg = re.sub(r'(width|height)="[^"]*mm" ', "", svg).replace(
        "<path", '<rect width="100%" height="100%" fill="#fff"/><path', 1
    )
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode()).decode()


def build_qr(bank_bin: str, account_no: str, amount: int, add_info: str) -> str:
    return qr_data_uri(build_qr_payload(bank_bin, account_no, amount, add_info))


async def send_telegram_message(bot_token: str, chat_id: str, text: str) -> Dict[str, Any]:
    token = (bot_token or "").strip()
    cid = (chat_id or "").strip()
    if not token or not cid:
        return {"ok": False, "error": "Thiếu Telegram Bot Token hoặc Chat ID"}
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(url, json={"chat_id": cid, "text": text, "parse_mode": "HTML"})
            return resp.json()
    except Exception as exc:
        return {"ok": False, "error": str(exc)}
