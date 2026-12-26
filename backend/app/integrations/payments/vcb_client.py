import asyncio
import base64
import contextlib
import hashlib
import json
import os
import re
import time
import uuid
from typing import Any, Callable, Dict, List, Optional

import httpx
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

from . import local_ocr

VCB_PUBLIC_KEY_B64 = "LS0tLS1CRUdJTiBQVUJMSUMgS0VZLS0tLS0KTUlJQklqQU5CZ2txaGtpRzl3MEJBUUVGQUFPQ0FROEFNSUlCQ2dLQ0FRRUFpa3FRckl6WkprVXZIaXNqZnU1WkNOK1RMeS8vNDNDSWM1aEpFNzA5VElLM0hiY0M5dnVjMitQUEV0STZwZVNVR3FPbkZvWU93bDNpOHJSZFNhSzE3RzJSWk4wMU1JcVJJSi82YWM5SDRMMTFkdGZRdFI3S0hxRjdLRDBmajZ2VTRrYjUrMGN3UjNSdW1CdkRlTWxCT2FZRXBLd3VFWTlFR3F5OWJjYjVFaE5HYnh4TmZiVWFvZ3V0VndHNUMxZUtZSXR6YVlkNnRhbzNncTdzd05IN3A2VWRsdHJDcHhTd0ZFdmM3ZG91RTJzS3JQRHA4MDdaRzJkRnNsS3h4bVI0V0hESFdmSDBPcHpyQjVLS1dRTnl6WHhUQlhlbHFyV1pFQ0xSeXBOcTdQKzFDeWZnVFNkUTM1ZmRPN00xTW5pU0JUMVYzM0xkaFhvNzMvOXFENWU1VlFJREFRQUIKLS0tLS1FTkQgUFVCTElDIEtFWS0tLS0t"


HOST = "https://digiapp.vietcombank.com.vn"


class VcbBusy(Exception):
    """Vietcombank chưa phục vụ được lúc này: trả trang trống, trang bảo trì, chặn vì gọi dồn, hoặc mất mạng. Chờ rồi thử lại là được."""


class VcbCrypto:
    def __init__(self) -> None:
        self._priv = rsa.generate_private_key(public_exponent=65537, key_size=1024)
        pub_pem = (
            self._priv.public_key()
            .public_bytes(encoding=serialization.Encoding.PEM, format=serialization.PublicFormat.SubjectPublicKeyInfo)
            .decode("ascii")
        )
        self.client_pub_key = re.sub("(-|(BEGIN|END) PUBLIC KEY|\\r|\\n)", "", pub_pem)
        vcb_pem = base64.b64decode(VCB_PUBLIC_KEY_B64)
        self._vcb_pub = serialization.load_pem_public_key(vcb_pem)

    def encrypt_request(self, payload: Dict[str, Any]) -> Dict[str, str]:
        aes_key = os.urandom(32)
        iv = os.urandom(16)
        data = {"clientPubKey": self.client_pub_key, **payload}
        raw = json.dumps(data, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        cipher = Cipher(algorithms.AES(aes_key), modes.CTR(iv))
        enc = cipher.encryptor()
        ct = enc.update(raw) + enc.finalize()
        d_b64 = base64.b64encode(iv + ct).decode("ascii")
        k_plain = base64.b64encode(aes_key)
        k_enc = self._vcb_pub.encrypt(k_plain, padding.PKCS1v15())
        return {"d": d_b64, "k": base64.b64encode(k_enc).decode("ascii")}

    def decrypt_response(self, resp: Dict[str, Any]) -> Dict[str, Any]:
        k_dec = self._priv.decrypt(base64.b64decode(resp["k"]), padding.PKCS1v15())
        aes_key = base64.b64decode(k_dec)
        raw = base64.b64decode(resp["d"])
        iv, ct = (raw[:16], raw[16:])
        cipher = Cipher(algorithms.AES(aes_key), modes.CTR(iv))
        dec = cipher.decryptor()
        pt = (dec.update(ct) + dec.finalize()).decode("utf-8")
        return json.loads(pt)


async def get_omo_balance(omo_key: str) -> Dict[str, Any]:
    if not omo_key:
        return {"ok": False, "balance": 0.0, "error": "Chưa cấu hình OMOCaptcha API Key"}
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            r = await client.post("https://api.omocaptcha.com/v2/getBalance", json={"clientKey": omo_key})
            jd = r.json()
            if jd.get("errorId", 0) != 0:
                return {"ok": False, "balance": 0.0, "error": str(jd.get("errorDescription") or jd.get("errorCode"))}
            bal = float(jd.get("balance") or 0.0)
            return {"ok": True, "balance": bal}
    except Exception as exc:
        return {"ok": False, "balance": 0.0, "error": str(exc)}


async def _solve_captcha_omo(
    img_b64: str, omo_key: str, on_omo_event: Optional[Callable[[str, str, str, float, str], Any]] = None
) -> Dict[str, Any]:
    if not omo_key:
        return {"ok": False, "text": "", "error": "Chưa cấu hình OMOCaptcha API Key", "low_balance": False}
    bal_info = await get_omo_balance(omo_key)
    cur_bal = float(bal_info.get("balance") or 0.0)
    if bal_info.get("ok") and cur_bal < 0.002:
        if on_omo_event:
            on_omo_event("VCB Bank Captcha", "ImageToTextTask", "FAIL", cur_bal, "Hết số dư OMOCaptcha")
        return {
            "ok": False,
            "text": "",
            "error": f"Hết số dư OMOCaptcha (${cur_bal:.4f})",
            "low_balance": True,
            "balance": cur_bal,
        }
    async with httpx.AsyncClient(timeout=20.0) as client:
        r = await client.post(
            "https://api.omocaptcha.com/v2/createTask",
            json={"clientKey": omo_key, "task": {"type": "ImageToTextTask", "imageBase64": img_b64}},
        )
        cr = r.json()
        if cr.get("errorId", 0) != 0:
            err_code = str(cr.get("errorCode") or "")
            err_desc = str(cr.get("errorDescription") or err_code)
            is_low = "BALANCE" in err_code.upper() or "BALANCE" in err_desc.upper()
            if on_omo_event:
                on_omo_event("VCB Bank Captcha", "ImageToTextTask", "FAIL", cur_bal, err_desc)
            return {"ok": False, "text": "", "error": err_desc, "low_balance": is_low, "balance": cur_bal}
        tid = cr.get("taskId")
        if not tid:
            return {"ok": False, "text": "", "error": "OMOCaptcha không trả về taskId", "low_balance": False}
        for _ in range(15):
            await asyncio.sleep(1.0)
            res = await client.post(
                "https://api.omocaptcha.com/v2/getTaskResult", json={"clientKey": omo_key, "taskId": tid}
            )
            jd = res.json()
            if jd.get("status") == "ready":
                txt = str(jd.get("solution", {}).get("text") or "").strip()
                after = await get_omo_balance(omo_key)
                nbal = float(after.get("balance") or cur_bal)
                if on_omo_event:
                    on_omo_event("VCB Bank Captcha", "ImageToTextTask", "OK", nbal, f"Giải mã: {txt}")
                return {"ok": True, "text": txt, "balance": nbal, "low_balance": nbal < 0.05}
    return {"ok": False, "text": "", "error": "OMOCaptcha timeout", "low_balance": False}


async def _solve_captcha_vcb(
    img_b64: str,
    omo_key: str,
    attempt: int = 0,
    on_omo_event: Optional[Callable[[str, str, str, float, str], Any]] = None,
) -> Dict[str, Any]:
    if attempt < 2:
        try:
            raw_bytes = base64.b64decode(img_b64)
            lres = await asyncio.to_thread(local_ocr.solve_captcha_text, raw_bytes, 5, True)
            txt = str(lres.get("text") or "").strip()
            if lres.get("ok") and len(txt) == 5:
                if on_omo_event:
                    on_omo_event(
                        "VCB Bank Captcha",
                        "Local AI OCR",
                        "OK",
                        0.0,
                        f"Giải mã: {txt} ({lres.get('votes', 0)}/{lres.get('total_votes', 0)} votes, lần {attempt + 1})",
                    )
                return {"ok": True, "text": txt, "balance": 0.0, "low_balance": False, "engine": "local_ocr"}
            err_msg = str(lres.get("error") or "Local AI OCR chưa nhận diện đủ 5 ký tự")
        except Exception as exc:
            err_msg = str(exc)
        if on_omo_event:
            on_omo_event("VCB Bank Captcha", "Local AI OCR", "FAIL", 0.0, f"{err_msg} (lần {attempt + 1})")
        return {"ok": False, "text": "", "error": err_msg, "low_balance": False, "retry_next": True}
    if omo_key:
        return await _solve_captcha_omo(img_b64, omo_key, on_omo_event=on_omo_event)
    return {
        "ok": False,
        "text": "",
        "error": "Local AI OCR thất bại sau 2 lần và chưa có OMOCaptcha Key dự phòng",
        "low_balance": False,
    }


PAGE = 40


def _incoming(rows: Any) -> List[Dict[str, Any]]:
    """Chỉ lấy tiền vào."""
    out: List[Dict[str, Any]] = []
    for tx in rows or []:
        if str(tx.get("CD")) != "+":
            continue
        amt = int(re.sub("[^\\d]", "", str(tx.get("Amount") or "0")) or 0)
        if amt <= 0:
            continue
        ref, note = str(tx.get("Reference") or tx.get("SeqNo") or ""), str(tx.get("Description") or "")
        day, at = tx.get("PostingDate", ""), tx.get("PostingTime", "")
        tx_id = f"VCB_{ref}" if ref else f"VCB_{day}_{at}_{amt}_{hashlib.md5(note.encode('utf-8')).hexdigest()[:8]}"
        out.append({"transaction_id": tx_id, "amount": amt, "content": note, "gate": "VIETCOMBANK", "raw_note": f"{day} {at}"})
    return out


class BuiltinVcbClient:
    def __init__(self) -> None:
        self.crypto = VcbCrypto()
        self.http: Optional[httpx.AsyncClient] = None
        self.session_id: Optional[str] = None
        self.cif: Optional[str] = None
        self.mobile_id: Optional[str] = None
        self.client_id: Optional[str] = None
        self._last_login_id: str = ""
        self.last_error: str = ""
        self.last_ok_at: int = 0
        self.cooldown_until: float = 0.0
        self.fails = 0  # số lần liên tiếp chưa đọc được
        self.stop_for: Any = None  # tài khoản, mật khẩu ngân hàng đã từ chối: không tự thử lại, tránh bị khóa

    def _client(self) -> httpx.AsyncClient:
        if self.http is None or self.http.is_closed:
            self.http = httpx.AsyncClient(timeout=18.0)
        return self.http

    async def reset(self) -> None:
        self.session_id = None
        c, self.http = self.http, None
        if c is not None:
            with contextlib.suppress(Exception):
                await c.aclose()

    async def _send(self, method: str, path: str, **kw: Any) -> httpx.Response:
        try:
            x = await self._client().request(method, HOST + path, **kw)
        except httpx.TimeoutException:
            raise VcbBusy("Vietcombank trả lời quá chậm") from None
        except httpx.HTTPError:
            raise VcbBusy("Không kết nối được Vietcombank") from None
        if x.status_code in (403, 429):
            raise VcbBusy(f"Vietcombank đang chặn vì gọi quá nhiều (mã {x.status_code})")
        if x.status_code >= 500:
            raise VcbBusy(f"Vietcombank đang bảo trì hoặc quá tải (mã {x.status_code})")
        if not x.content:
            raise VcbBusy("Vietcombank trả về trang trống")
        return x

    def _headers(self, login_id: str) -> Dict[str, str]:
        lim = hashlib.sha256((login_id + "1236q93-@u9").encode("utf-8")).hexdigest()
        req_id = f"{int(time.time() * 1000)}{int(os.urandom(1)[0] % 90 + 10)}"
        return {
            "X-Request-ID": req_id,
            "X-Channel": "Web",
            "X-Lim-ID": lim,
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

    async def _post(self, path: str, body: Dict[str, Any], login_id: str) -> Dict[str, Any]:
        enc_body = self.crypto.encrypt_request(body)
        x = await self._send("POST", path, json=enc_body, headers=self._headers(login_id))
        try:
            jd = x.json()
            if isinstance(jd, dict) and "d" in jd and "k" in jd:
                jd = self.crypto.decrypt_response(jd)
        except ValueError:  # trang bảo trì, hoặc gói mã hóa bị cắt giữa chừng
            raise VcbBusy("Vietcombank trả về trang bảo trì thay vì dữ liệu") from None
        if not isinstance(jd, dict):
            raise VcbBusy("Vietcombank trả về dữ liệu lạ")
        return jd

    async def login(
        self,
        login_id: str,
        password: str,
        omo_key: str,
        device_id: str = "",
        on_omo_event: Optional[Callable[[str, str, str, float, str], Any]] = None,
    ) -> Dict[str, Any]:
        browser_id = (device_id or "").strip() or hashlib.md5(login_id.encode("utf-8")).hexdigest()
        max_attempts = 4 if omo_key else 2
        for attempt in range(max_attempts):
            cap_tok = str(uuid.uuid4())
            cr = await self._send("GET", f"/utility-service/v2/captcha/MASS/{cap_tok}")
            if cr.content[:1] in (b"<", b"{"):
                raise VcbBusy("Vietcombank chưa gửi ảnh mã kiểm tra")
            cap_b64 = base64.b64encode(cr.content).decode("ascii")
            cap_res = await _solve_captcha_vcb(cap_b64, omo_key, attempt=attempt, on_omo_event=on_omo_event)
            if not cap_res.get("ok"):
                if cap_res.get("retry_next") and attempt + 1 < max_attempts:
                    continue
                self.last_error = str(cap_res.get("error") or "Lỗi captcha")
                self.cooldown_until = time.time() + (300 if cap_res.get("low_balance") else 60)
                return {"ok": False, "error": self.last_error, "low_balance": cap_res.get("low_balance")}
            cap_val = str(cap_res.get("text") or "")
            if len(cap_val) != 5:
                continue
            res = await self._post(
                "/authen-service/v1/login",
                {
                    "captchaToken": cap_tok,
                    "captchaValue": cap_val,
                    "password": password,
                    "user": login_id,
                    "browserId": browser_id,
                    "mid": 6,
                    "lang": "vi",
                    "E": None,
                    "sessionId": None,
                    "DT": "Windows",
                    "PM": "Chrome 126.0.0.0",
                    "OV": "10",
                    "appVersion": "",
                },
                login_id,
            )
            code = str(res.get("code") or "")
            des = str(res.get("des") or "")
            if code == "00" and res.get("sessionId"):
                info = res.get("userInfo") or {}
                self.session_id = res["sessionId"]
                self.cif = info.get("cif")
                self.mobile_id = info.get("mobileId")
                self.client_id = info.get("clientId")
                self._last_login_id = login_id
                self.last_error = ""
                self.last_ok_at = int(time.time())
                self.cooldown_until = 0.0
                return {"ok": True, "balance": cap_res.get("balance")}
            if "mã kiểm tra" in des.lower() and "mật khẩu" not in des.lower() and attempt + 1 < max_attempts:
                continue
            if code == "20231":
                self.last_error = "VCB (20231): Trình duyệt chưa xác thực. Hãy đăng nhập https://vcbdigibank.vietcombank.com.vn/ 1 lần trên trình duyệt này (xác thực OTP), rồi bấm 'Lấy Browser ID' và Lưu."
                self.cooldown_until = time.time() + 600
                return {"ok": False, "error": self.last_error, "code": code, "need_browser_verify": True}
            self.last_error = f"VCB ({code}): {des}" if des else f"Mã lỗi VCB: {code}"
            if "mã kiểm tra" not in des.lower() and any(w in des.lower() for w in ("mật khẩu", "khóa", "khoá", "không đúng", "không chính xác")):
                self.stop_for = (login_id, password)  # thử tiếp mật khẩu sai là ngân hàng khóa tài khoản
                self.last_error += ". Đã ngừng thử để tránh bị khóa, sửa lại rồi bấm Thử kết nối"
            self.cooldown_until = time.time() + 90
            return {"ok": False, "error": self.last_error, "code": code}
        self.last_error = f"Giải mã captcha VCB thất bại {max_attempts} lần liên tiếp"
        self.cooldown_until = time.time() + 60
        return {"ok": False, "error": self.last_error}

    async def _page(self, login_id: str, account: str, browser_id: str, since: str, page: int) -> Dict[str, Any]:
        return await self._post(
            "/bank-service/v1/transaction-history",
            {
                "accountNo": account,
                "accountType": "D",
                "fromDate": since,
                "toDate": time.strftime("%d/%m/%Y"),
                "pageIndex": page,
                "lengthInPage": PAGE,
                "mid": 14,
                "lang": "vi",
                "user": login_id,
                "cif": self.cif,
                "mobileId": self.mobile_id,
                "clientId": self.client_id,
                "browserId": browser_id,
                "E": None,
                "sessionId": self.session_id,
                "DT": "Windows",
                "PM": "Chrome 126.0.0.0",
                "OV": "10",
                "appVersion": "",
            },
            login_id,
        )

    async def fetch_transactions(
        self,
        login_id: str,
        password: str,
        account: str,
        omo_key: str,
        device_id: str = "",
        on_omo_event: Optional[Callable[[str, str, str, float, str], Any]] = None,
        on_bank_error: Optional[Callable[[str], Any]] = None,
        seen: Optional[Callable[[str], bool]] = None,
    ) -> List[Dict[str, Any]]:
        """seen: giao dịch đã ghi rồi. Trang nào còn giao dịch mới thì đọc tiếp trang sau, để giờ cao điểm không sót."""
        if self.stop_for:
            if self.stop_for == (login_id, password):
                return []
            self.stop_for, self.cooldown_until = None, 0.0  # đã sửa tài khoản hoặc mật khẩu thì thử lại ngay
        if time.time() < self.cooldown_until:
            return []
        browser_id = (device_id or "").strip() or hashlib.md5(login_id.encode("utf-8")).hexdigest()
        # đọc từ hôm qua; vừa mở web hoặc gián đoạn lâu hơn thì lùi đến 3 ngày, bằng hạn khớp lệnh nạp
        back = min(3, max(1, int((time.time() - self.last_ok_at) // 86400) + 1)) if self.last_ok_at else 3
        since = time.strftime("%d/%m/%Y", time.localtime(time.time() - back * 86400))
        res: Dict[str, Any] = {}
        for turn in range(2):
            if not self.session_id or self._last_login_id != login_id:
                lr = await self.login(login_id, password, omo_key, device_id=device_id, on_omo_event=on_omo_event)
                if not lr.get("ok"):
                    if on_bank_error and lr.get("error"):
                        on_bank_error(str(lr["error"]))
                    return []
            res = await self._page(login_id, account, browser_id, since, 0)
            if str(res.get("code")) == "00":
                break
            self.session_id = None  # phiên hết hạn: đăng nhập lại ngay trong lượt này, khách khỏi chờ thêm
            if turn:
                raise VcbBusy(str(res.get("des") or f"Vietcombank chưa cho đọc giao dịch (mã {res.get('code')})"))
        out = _incoming(res.get("transactions"))
        page, rows = 1, res.get("transactions") or []
        while seen and len(rows) >= PAGE and page < 50 and (not _incoming(rows) or any(not seen(t["transaction_id"]) for t in _incoming(rows))):
            res = await self._page(login_id, account, browser_id, since, page)
            if str(res.get("code")) != "00":  # đọc dở thì bỏ cả lượt, lượt sau đọc lại đủ, không để sót trang sau
                self.session_id = None
                raise VcbBusy("Vietcombank ngắt khi đang đọc giao dịch")
            rows = res.get("transactions") or []
            out += _incoming(rows)
            page += 1
        self.last_ok_at, self.last_error, self.fails = int(time.time()), "", 0
        return out[::-1]  # ghi từ cũ đến mới: lỡ dừng giữa chừng thì trang đầu vẫn còn cái chưa ghi, lượt sau đọc tiếp

    async def busy(self, why: str) -> None:
        """Chờ lâu dần giữa các lần thử: 10, 20, 40 giây, tối đa 2 phút. Từ lần thứ hai thì nối lại từ đầu."""
        self.fails += 1
        self.last_error = why
        self.cooldown_until = max(self.cooldown_until, time.time() + min(120, 10 * 2 ** (self.fails - 1)))
        if self.fails >= 2:
            await self.reset()

    def status_dict(self) -> Dict[str, Any]:
        return {
            "connected": bool(self.session_id),
            "last_ok_at": self.last_ok_at,
            "last_error": self.last_error,
            "fails": self.fails,
            "cooldown_left": max(0, int(self.cooldown_until - time.time())),
        }


_vcb_singleton = BuiltinVcbClient()


async def poll_vcb_once(
    login_id: str,
    password: str,
    account: str,
    omo_key: str,
    on_payment: Callable[[Dict[str, Any]], Any],
    device_id: str = "",
    on_omo_event: Optional[Callable[[str, str, str, float, str], Any]] = None,
    on_bank_error: Optional[Callable[[str], Any]] = None,
    seen: Optional[Callable[[str], bool]] = None,
) -> None:
    if not (login_id and password and account):
        return
    v = _vcb_singleton
    try:
        items = await v.fetch_transactions(
            login_id.strip(), password, account.strip(), omo_key.strip(), device_id=device_id, on_omo_event=on_omo_event, on_bank_error=on_bank_error, seen=seen
        )
    except VcbBusy as e:
        await v.busy(str(e))
        return
    except Exception as e:
        await v.busy(f"Chưa đọc được giao dịch ({type(e).__name__})")
        return
    for p in items:
        try:
            await on_payment(p)
        except Exception as e:  # một giao dịch lỗi không được chặn các giao dịch sau
            if on_bank_error:
                on_bank_error(f"Chưa ghi được giao dịch {p['transaction_id']}: {str(e)[:120]}")


async def test_vcb_login(
    login_id: str,
    password: str,
    account: str,
    omo_key: str,
    device_id: str = "",
    on_omo_event: Optional[Callable[[str, str, str, float, str], Any]] = None,
) -> Dict[str, Any]:
    if not (login_id and password and account):
        return {"ok": False, "error": "Vui lòng nhập đủ Số tài khoản, Tên đăng nhập Bank và Mật khẩu Bank"}
    try:
        _vcb_singleton.cooldown_until, _vcb_singleton.stop_for = 0.0, None
        res = await _vcb_singleton.login(
            login_id.strip(), password, omo_key.strip(), device_id=device_id, on_omo_event=on_omo_event
        )
        _vcb_singleton.fails = 0 if res.get("ok") else _vcb_singleton.fails
        return res
    except VcbBusy as exc:
        return {"ok": False, "error": f"{exc}, thử lại sau ít phút"}
    except Exception as exc:
        return {"ok": False, "error": str(exc)}
