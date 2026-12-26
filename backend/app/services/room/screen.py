"""Chụp màn hình máy chủ và cắt thành ô. Mỗi người xem chỉ nhận những ô khác với hình họ đang có, nên lúc gõ chữ chỉ tốn vài KB."""

import io
import struct
import zlib
from typing import Dict, Iterable, List, Optional, Tuple

from PIL import Image

TILE, WIDE, QUALITY = 160, 1600, 62


def grab():
    """Ảnh màn hình chính, dạng RGB. Màn hình khóa hoặc máy không có màn hình thì ném lỗi."""
    from PIL import ImageGrab

    return ImageGrab.grab().convert("RGB")


class Frame:
    """Hình mới nhất, số phiên bản từng ô và bản nén dùng chung cho mọi người xem."""

    def __init__(self) -> None:
        self.im = None
        self.size = (0, 0)
        self.sum: List[int] = []
        self.ver: List[int] = []
        self.n = 0
        self._jpg: Dict[int, Tuple[int, bytes]] = {}

    def boxes(self) -> List[Tuple[int, int, int, int]]:
        w, h = self.size
        return [(x, y, min(x + TILE, w), min(y + TILE, h)) for y in range(0, h, TILE) for x in range(0, w, TILE)]

    def put(self, im) -> int:
        """Nhận hình mới, trả số ô đã đổi."""
        from PIL import Image

        if im.width > WIDE:
            im = im.resize((WIDE, round(im.height * WIDE / im.width)), Image.Resampling.BILINEAR if im.width < WIDE * 1.4 else Image.Resampling.BOX)
        self.n += 1
        if im.size != self.size:
            self.size, self.sum, self._jpg = im.size, [], {}
        self.im = im
        new = [zlib.crc32(im.crop(b).tobytes()) for b in self.boxes()]
        if not self.sum:
            self.sum, self.ver = new, [self.n] * len(new)
            return len(new)
        ch = 0
        for i, s in enumerate(new):
            if s != self.sum[i]:
                self.sum[i], self.ver[i], ch = s, self.n, ch + 1
        return ch

    def since(self, seen: int) -> List[int]:
        return [i for i, v in enumerate(self.ver) if v > seen]

    def pack(self, ids: Iterable[int]) -> bytes:
        """Gói gửi đi: loại 2, số nguồn (0 là máy chủ), số hình, cỡ hình, rồi từng ô (vị trí, độ dài, JPEG)."""
        box, out = self.boxes(), []
        ids = list(ids)
        for i in ids:
            c = self._jpg.get(i)
            if not c or c[0] != self.ver[i]:
                b = io.BytesIO()
                self.im.crop(box[i]).save(b, "JPEG", quality=QUALITY, subsampling=0)
                c = self._jpg[i] = (self.ver[i], b.getvalue())
            out.append(struct.pack("<HHI", box[i][0], box[i][1], len(c[1])) + c[1])
        return struct.pack("<BHIHHH", 2, 0, self.n, *self.size, len(ids)) + b"".join(out)


THUMB = 480


def small(im: Image.Image) -> bytes:
    im = im.convert("RGB")
    im.thumbnail((THUMB, THUMB))
    b = io.BytesIO()
    im.save(b, "JPEG", quality=70)
    return b.getvalue()


class Feed:
    """Màn hình một người chia sẻ từ trình duyệt. Trình duyệt đã cắt ô và nén, ở đây chỉ giữ bản mới nhất của từng ô để ai vào sau cũng có đủ hình."""

    def __init__(self, sid: int) -> None:
        self.id, self.n, self.size = sid, 0, (0, 0)
        self.tile: Dict[Tuple[int, int], Tuple[int, bytes]] = {}

    def put(self, b: bytes) -> bool:
        """Nhận gói từ trình duyệt: loại 4 (màn hình) hoặc 5 (camera, một ô trọn khung), cỡ hình, số ô, rồi từng ô. Gói lạ thì bỏ."""
        if len(b) < 7 or len(b) > 4_000_000:
            return False
        w, h, n = struct.unpack_from("<HHH", b, 1)
        if not (16 <= w <= 1920 and 16 <= h <= 1920) or n > 400:
            return False
        new, p = {}, 7
        for _ in range(n):
            if p + 8 > len(b):
                return False
            x, y, z = struct.unpack_from("<HHI", b, p)
            p += 8
            if x >= w or y >= h or x % TILE or y % TILE or not 100 < z < 400_000 or b[p : p + 2] != b"\xff\xd8" or p + z > len(b):
                return False
            new[(x, y)] = b[p : p + z]
            p += z
        if (w, h) != self.size:
            self.size, self.tile = (w, h), {}
        self.n += 1
        for k, v in new.items():
            self.tile[k] = (self.n, v)
        return bool(new)

    def since(self, seen: int) -> List[Tuple[int, int]]:
        return [k for k, v in self.tile.items() if v[0] > seen]

    def thumb(self, tile: Dict[Tuple[int, int], Tuple[int, bytes]], size: Tuple[int, int]) -> bytes:
        """Ảnh nhỏ để xem trước. Camera chỉ có một ô thì trả thẳng, khỏi nén lại."""
        if len(tile) == 1 and size[0] <= THUMB:
            return next(iter(tile.values()))[1]
        im = Image.new("RGB", size)
        for at, (_, b) in tile.items():
            im.paste(Image.open(io.BytesIO(b)), at)
        return small(im)

    def pack(self, ids: Iterable[Tuple[int, int]]) -> bytes:
        out = [struct.pack("<HHI", x, y, len(self.tile[(x, y)][1])) + self.tile[(x, y)][1] for x, y in ids]
        return struct.pack("<BHIHHH", 2, self.id, self.n, *self.size, len(out)) + b"".join(out)


def error(e: Optional[BaseException]) -> str:
    return "Máy chủ đang khóa màn hình" if isinstance(e, OSError) else "Máy chủ chưa chụp được màn hình"
