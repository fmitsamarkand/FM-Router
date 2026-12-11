"""Раздача нового пароля Wi‑Fi после смены.

Роутер не может сам «передать» пароль устройствам — так устроен Wi‑Fi: пароль хранится
на каждом устройстве. Поэтому:
  • этот компьютер — программа сама обновляет сохранённую сеть Windows (netsh), и он
    переподключится с новым паролем;
  • телефоны и планшеты — QR-код: навели камеру, нажали «Подключиться» (Android и iPhone
    понимают такие коды без приложений).
"""
from __future__ import annotations

import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from xml.sax.saxutils import escape

try:
    import qrcode
except ImportError:
    qrcode = None

NO_WINDOW = 0x08000000  # CREATE_NO_WINDOW — без мигающего чёрного окна


def _wifi_escape(s: str) -> str:
    return re.sub(r'([\\;,:"])', r"\\\1", s)


def _wifi_data(ssid: str, password: str, hidden: bool) -> str:
    # H:true — сеть скрыта: телефон будет искать её сам, а не в списке
    return f"WIFI:T:WPA;S:{_wifi_escape(ssid)};P:{_wifi_escape(password)};{'H:true;' if hidden else ''};"


def qr_svg(ssid: str, password: str, hidden: bool = False) -> str:
    """QR-код «подключиться к Wi‑Fi» в виде SVG (тёмные квадраты на белом — так его читают все камеры)."""
    if qrcode is None:
        return ""
    data = _wifi_data(ssid, password, hidden)
    q = qrcode.QRCode(border=0, error_correction=qrcode.constants.ERROR_CORRECT_M)
    q.add_data(data)
    q.make(fit=True)
    m = q.get_matrix()
    n, pad = len(m), 3
    path = "".join(f"M{x + pad},{y + pad}h1v1h-1z" for y, row in enumerate(m) for x, v in enumerate(row) if v)
    size = n + pad * 2
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {size} {size}" shape-rendering="crispEdges">'
            f'<rect width="{size}" height="{size}" rx="2" fill="#fff"/><path d="{path}" fill="#06100a"/></svg>')


def qr_card_png(ssid: str, password: str, band: str = "", hidden: bool = False) -> bytes:
    """Карточка для отправки в мессенджер: QR-код, имя сети и пароль — чтобы ноутбук подключить вручную."""
    from io import BytesIO
    from PIL import Image, ImageDraw, ImageFont

    q = qrcode.QRCode(border=0, error_correction=qrcode.constants.ERROR_CORRECT_M)
    q.add_data(_wifi_data(ssid, password, hidden))
    q.make(fit=True)
    m = q.get_matrix()
    cell = max(10, 560 // len(m))
    side = cell * len(m)
    W, pad = side + 160, 80
    H = pad + side + 300
    img = Image.new("RGB", (W, H), "#040806")
    d = ImageDraw.Draw(img)
    # фирменная подложка: белая плашка с кодом на тёмно-зелёном фоне
    d.rounded_rectangle((pad - 30, pad - 30, pad + side + 30, pad + side + 30), radius=36, fill="#ffffff",
                        outline="#1fdf64", width=4)
    for y, row in enumerate(m):
        for x, v in enumerate(row):
            if v:
                d.rectangle((pad + x * cell, pad + y * cell, pad + (x + 1) * cell - 1, pad + (y + 1) * cell - 1),
                            fill="#06100a")

    def font(size: int, bold: bool = False):
        for name in (("segoeuib.ttf", "arialbd.ttf") if bold else ("segoeui.ttf", "arial.ttf")):
            try:
                return ImageFont.truetype(name, size)
            except OSError:
                continue
        return ImageFont.load_default()

    y = pad + side + 62
    for text, f, color in ((ssid, font(44, True), "#ffffff"),
                           (f"Пароль: {password}", font(32, True), "#b5ffcb"),
                           ("Наведите камеру телефона и нажмите «Подключиться»", font(24), "#9fb3a8"),
                           (f"Wi‑Fi {band} · FM Router" if band else "FM Router", font(22), "#5f7a6c")):
        w = d.textlength(text, font=f)
        d.text(((W - w) / 2, y), text, font=f, fill=color)
        y += f.size + 18
    out = BytesIO()
    img.save(out, "PNG")
    return out.getvalue()


def save_png(data: bytes, ssid: str) -> Path:
    """Сохраняет картинку в «Загрузки» и показывает её в Проводнике."""
    folder = Path.home() / "Downloads"
    folder.mkdir(exist_ok=True)
    safe = re.sub(r'[\\/:*?"<>|]+', "_", ssid).strip() or "Wi-Fi"
    path = folder / f"Wi-Fi {safe}.png"
    path.write_bytes(data)
    subprocess.Popen(["explorer", "/select,", str(path)], creationflags=NO_WINDOW)
    return path


def copy_png(data: bytes) -> None:
    """Кладёт картинку в буфер обмена Windows — дальше Ctrl+V в Telegram/WhatsApp."""
    import ctypes
    from ctypes import wintypes
    from io import BytesIO
    from PIL import Image

    bmp = BytesIO()
    Image.open(BytesIO(data)).convert("RGB").save(bmp, "BMP")
    dib = bmp.getvalue()[14:]  # без заголовка файла BMP — это формат CF_DIB
    k32, u32 = ctypes.windll.kernel32, ctypes.windll.user32
    k32.GlobalAlloc.restype = wintypes.HGLOBAL
    k32.GlobalAlloc.argtypes = (wintypes.UINT, ctypes.c_size_t)
    k32.GlobalLock.restype = ctypes.c_void_p
    k32.GlobalLock.argtypes = (wintypes.HGLOBAL,)
    k32.GlobalUnlock.argtypes = (wintypes.HGLOBAL,)
    u32.SetClipboardData.argtypes = (wintypes.UINT, wintypes.HANDLE)
    h = k32.GlobalAlloc(0x0002, len(dib))  # GMEM_MOVEABLE
    ctypes.memmove(k32.GlobalLock(h), dib, len(dib))
    k32.GlobalUnlock(h)
    if not u32.OpenClipboard(None):
        raise OSError("буфер обмена занят другой программой")
    try:
        u32.EmptyClipboard()
        if not u32.SetClipboardData(8, h):  # CF_DIB
            raise OSError("Windows не приняла картинку")
    finally:
        u32.CloseClipboard()


def _netsh(cmd: str) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, creationflags=NO_WINDOW, timeout=20)


def update_windows_profile(ssid: str, password: str) -> dict:
    """Меняет пароль в сохранённой сети Windows с этим именем. Ничего не создаёт, если сети нет.

    Возвращает {"status": "updated" | "none" | "error", "message": "..."}.
    """
    if not ssid or '"' in ssid:
        return {"status": "error", "message": "Имя сети не подходит для автоматического обновления."}
    tmp = Path(tempfile.mkdtemp(prefix="fmr_"))
    try:
        try:
            _netsh(f'netsh wlan export profile name="{ssid}" folder="{tmp}"')
        except (OSError, subprocess.TimeoutExpired):
            return {"status": "none", "message": "На этом компьютере нет Wi‑Fi."}
        files = list(tmp.glob("*.xml"))
        if not files:
            return {"status": "none", "message": f"Этот компьютер не сохранял сеть «{ssid}» — менять нечего."}
        done = 0
        for f in files:
            xml = f.read_bytes().decode("utf-8-sig", errors="replace")
            if "<sharedKey>" not in xml:
                continue  # открытая или корпоративная сеть — пароля здесь нет
            key = (f"<sharedKey><keyType>passPhrase</keyType><protected>false</protected>"
                   f"<keyMaterial>{escape(password)}</keyMaterial></sharedKey>")
            xml = re.sub(r"<sharedKey>.*?</sharedKey>", key, xml, flags=re.S)
            f.write_text(xml, encoding="utf-8")
            r = _netsh(f'netsh wlan add profile filename="{f}"')
            if r.returncode != 0:  # общий профиль менять нельзя — сохраняем для текущего пользователя
                r = _netsh(f'netsh wlan add profile filename="{f}" user=current')
            if r.returncode == 0:
                done += 1
        if done:
            return {"status": "updated",
                    "message": f"Пароль сети «{ssid}» на этом компьютере обновлён — он переподключится сам."}
        return {"status": "error", "message": "Windows не дала обновить сохранённую сеть."}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)  # во временных файлах был пароль открытым текстом
