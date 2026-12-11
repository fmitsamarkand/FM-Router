"""Определение типа и модели устройства: телефон, планшет, ноутбук, ПК, телевизор…

Источники (по убыванию надёжности):
  1. имя устройства в сети (DHCP hostname): «Galaxy-A17», «Redmi-Note-12», «LAPTOP-7F3K2», «iPad»…
  2. подсказки роутера, если он их отдаёт (класс DHCP: «android-dhcp-14», «MSFT 5.0»…);
  3. производитель по MAC-адресу — официальный список IEEE (библиотека netaddr, без интернета);
  4. «случайный» MAC (так прячутся современные телефоны) — скорее всего смартфон.
Ручные правки пользователя (имя и тип) хранятся отдельно и всегда важнее автоматики.
"""
from __future__ import annotations

import json
import os
import re
import threading
from dataclasses import dataclass
from pathlib import Path

try:
    from netaddr import EUI
except ImportError:  # без netaddr просто не будет производителя по MAC
    EUI = None

KINDS = {
    "phone": "Телефон",
    "tablet": "Планшет",
    "laptop": "Ноутбук",
    "desktop": "Компьютер",
    "tv": "Телевизор",
    "printer": "Принтер",
    "console": "Игровая приставка",
    "watch": "Часы",
    "speaker": "Умная колонка",
    "camera": "Камера",
    "network": "Сетевое устройство",
    "iot": "Умное устройство",
    "unknown": "Устройство",
}


@dataclass
class DeviceInfo:
    kind: str = "unknown"
    brand: str = ""
    model: str = ""            # «Samsung Galaxy A17», «Apple iPhone», «Ноутбук Windows»…
    vendor: str = ""           # производитель по MAC (как в базе IEEE, коротко)
    random_mac: bool = False
    sure: bool = False         # True — определено по имени или вручную; False — догадка

    @property
    def kind_label(self) -> str:
        return KINDS.get(self.kind, KINDS["unknown"])

    def to_dict(self) -> dict:
        return {"kind": self.kind, "kind_label": self.kind_label, "brand": self.brand, "model": self.model,
                "vendor": self.vendor, "random_mac": self.random_mac, "sure": self.sure}


# ---------- 1. правила по имени устройства ----------
# (регулярное выражение, тип, бренд, как показать модель: None — взять из имени, строка — готовое имя)
NAME_RULES: list[tuple[str, str, str, str | None]] = [
    # Apple
    (r"\bipad", "tablet", "Apple", None),
    (r"\biphone", "phone", "Apple", None),
    (r"macbook", "laptop", "Apple", None),
    (r"\bimac\b", "desktop", "Apple", "iMac"),
    (r"mac-?mini", "desktop", "Apple", "Mac mini"),
    (r"mac-?studio", "desktop", "Apple", "Mac Studio"),
    (r"apple-?tv", "tv", "Apple", "Apple TV"),
    (r"apple-?watch", "watch", "Apple", "Apple Watch"),
    (r"homepod", "speaker", "Apple", "HomePod"),
    # Samsung
    (r"galaxy-?tab|\bsm-[tx]\d{3}", "tablet", "Samsung", None),
    (r"galaxy-?watch|\bsm-r\d{3}", "watch", "Samsung", None),
    (r"galaxy-?book", "laptop", "Samsung", None),
    (r"\bgalaxy|\bsm-[asmgfnej]\d{2,4}", "phone", "Samsung", None),
    (r"samsung.*tv|\[tv\]|tizen", "tv", "Samsung", "Samsung TV"),
    # Xiaomi / Redmi / POCO
    (r"(redmi|xiaomi|mi)-?pad", "tablet", "Xiaomi", None),
    (r"mi-?box|mi-?tv|xiaomi-?tv", "tv", "Xiaomi", None),
    (r"redmi-?book|mi-?notebook|xiaomi-?book", "laptop", "Xiaomi", None),
    (r"\bredmi|\bpoco|\bxiaomi|\bmi-?\d|\bmi-?note|\bmi-?a\d", "phone", "Xiaomi", None),
    # Huawei / Honor
    (r"matepad|mediapad|honor-?pad", "tablet", "Huawei", None),
    (r"matebook|magicbook", "laptop", "Huawei", None),
    (r"\bhonor", "phone", "Honor", None),
    (r"\bhuawei|\bnova-?\d|\bp\d{2}-?(pro|lite)", "phone", "Huawei", None),
    # Другие телефоны
    (r"\boppo|\breno-?\d|\bcph\d{4}", "phone", "OPPO", None),
    (r"\brealme|\brmx\d{4}", "phone", "realme", None),
    (r"\bvivo", "phone", "vivo", None),
    (r"oneplus", "phone", "OnePlus", None),
    (r"pixel-?tablet", "tablet", "Google", None),
    (r"\bpixel", "phone", "Google", None),
    (r"\btecno|\bspark-?\d|\bcamon", "phone", "Tecno", None),
    (r"\binfinix", "phone", "Infinix", None),
    (r"\bitel", "phone", "itel", None),
    (r"\bmoto|motorola", "phone", "Motorola", None),
    (r"\bnokia", "phone", "Nokia", None),
    (r"xperia", "phone", "Sony", None),
    (r"\bzte|\bblade", "phone", "ZTE", None),
    (r"\bmeizu", "phone", "Meizu", None),
    (r"nothing-?phone", "phone", "Nothing", None),
    # Lenovo
    (r"lenovo-?tab|\btb-?\w\d|yoga-?tab", "tablet", "Lenovo", None),
    (r"thinkpad|ideapad|\blegion|\byoga", "laptop", "Lenovo", None),
    (r"thinkcentre|ideacentre", "desktop", "Lenovo", None),
    # Компьютеры
    (r"^laptop-[a-z0-9]{3,}$", "laptop", "", "Ноутбук Windows"),
    (r"^desktop-[a-z0-9]{3,}$", "desktop", "", "Компьютер Windows"),
    (r"^win-[a-z0-9]{6,}$", "desktop", "", "Компьютер Windows"),
    (r"vivobook|zenbook|rog-|tuf-", "laptop", "ASUS", None),
    (r"aspire|swift-|nitro", "laptop", "Acer", None),
    (r"latitude|inspiron|xps-|vostro", "laptop", "Dell", None),
    (r"elitebook|probook|pavilion|envy|omen|victus", "laptop", "HP", None),
    (r"raspberry|\braspi", "desktop", "Raspberry Pi", "Raspberry Pi"),
    (r"surface", "laptop", "Microsoft", None),
    # ТВ, приставки, колонки
    (r"lgwebos|webostv|\blg-?tv", "tv", "LG", "LG TV"),
    (r"bravia", "tv", "Sony", "Sony BRAVIA"),
    (r"chromecast", "tv", "Google", "Chromecast"),
    (r"android-?tv|smart-?tv|\btv\b|-tv$|^tv-", "tv", "", None),
    (r"playstation|\bps[345]\b", "console", "Sony", None),
    (r"xbox", "console", "Microsoft", None),
    (r"nintendo|switch-?\w*$", "console", "Nintendo", None),
    (r"yandex-?(station|stantsiya)|yandexstation|\balice\b|\balisa\b", "speaker", "Яндекс", "Яндекс Станция"),
    (r"yandex-?module|yandex-?tv", "tv", "Яндекс", None),
    (r"\becho\b|amazon-?echo|google-?home|\bnest-", "speaker", "", None),
    (r"\bwatch\b|-watch", "watch", "", None),
    # Принтеры
    (r"^hp[0-9a-f]{6}$|^npi[0-9a-f]{6}$", "printer", "HP", "Принтер HP"),
    (r"^hp-|officejet|deskjet|laserjet", "printer", "HP", None),
    (r"epson", "printer", "Epson", None),
    (r"canon", "printer", "Canon", None),
    (r"brother|^brn[0-9a-f]+$|^brw[0-9a-f]+$", "printer", "Brother", None),
    (r"kyocera|xerox|ricoh|pantum|^npi[0-9a-f]+", "printer", "", None),
    # Камеры и видеорегистраторы (раньше сетевых правил: Tapo/VIGI — это TP-Link)
    (r"\bnvr|\bdvr|\bxvr|\bhvr", "camera", "", "Видеорегистратор"),
    (r"hikvision|\bds-2cd|\bds-2de", "camera", "Hikvision", None),
    (r"dahua|\bipc-hf|\bipc-hd", "camera", "Dahua", None),
    (r"ezviz", "camera", "EZVIZ", None),
    (r"\bimou", "camera", "Imou", None),
    (r"uniview|\bunv\b|\bipc\d{4}", "camera", "Uniview", None),
    (r"reolink", "camera", "Reolink", None),
    (r"\btapo|^c[1-5]\d{2}([-_].*)?$|\bvigi", "camera", "TP-Link", None),
    (r"chuangmi|isa-?camera|mijia-?camera|xiaomi-?camera|mi-?camera", "camera", "Xiaomi", None),
    (r"\baxis-|\baxis$", "camera", "Axis", None),
    (r"wisenet|hanwha", "camera", "Hanwha", None),
    (r"tiandy|trassir|hiwatch|polyvision|novicam|\bbeward|\bsatvision|\boptimus", "camera", "", None),
    (r"ipcam|ip-?cam|\bcam\b|camera|\bcam\d|[-_]cam$|kamera|камера", "camera", "", None),
    # Умный дом
    (r"^esp[-_]|esp32|esp8266|tuya|smart-?life|sonoff|yeelight|shelly|mijia|lumi-", "iot", "", None),
    # Сеть
    (r"tp-?link|archer|deco|mercusys|keenetic|mikrotik|zyxel|^ap-|router|repeater|extender", "network", "", None),
    # Общие Android-имена
    (r"^android[-_]?[0-9a-f]{6,}", "phone", "", "Android-устройство"),
]
# Камеры проверяем первыми: «xiaomi-camera» — камера, а не телефон Xiaomi; «Tapo» — камера, а не роутер TP-Link
_ORDERED = [r for r in NAME_RULES if r[1] == "camera"] + [r for r in NAME_RULES if r[1] != "camera"]
_COMPILED = [(re.compile(p, re.I), k, b, m) for p, k, b, m in _ORDERED]


def _pretty_model(hostname: str, brand: str, keep_dash: bool = False) -> str:
    # у камер и принтеров дефис — часть модели (DS-2CD1043G2), у телефонов — разделитель слов
    hostname = re.sub(r"(?i)[-_ ](?=[0-9a-f]*\d)[0-9a-f]{4,6}$", "", hostname)  # «Tapo_C200_A1B2» — хвост из MAC
    s = re.sub(r"_+" if keep_dash else r"[-_]+", " ", hostname).strip()
    s = re.sub(r"(?i)^(my|мой|моя)\s+", "", s)
    s = re.sub(r"(?i)\b(iphone|ipad|macbook)\b", lambda m: {"iphone": "iPhone", "ipad": "iPad", "macbook": "MacBook"}[m.group(1).lower()], s)
    words = []
    for w in s.split():
        words.append(w if (any(c.isupper() for c in w[1:]) or any(c.isdigit() for c in w)) else w[:1].upper() + w[1:])
    s = " ".join(words)
    if brand and brand.lower() not in s.lower():
        s = f"{brand} {s}"
    return s


def from_name(hostname: str) -> DeviceInfo | None:
    h = (hostname or "").strip()
    if not h or h.lower() in ("без имени", "unknown", "*"):
        return None
    for rx, kind, brand, model in _COMPILED:
        if rx.search(h):
            if model is None:
                # «Ivans-iPhone» -> «Apple iPhone»; «Galaxy-A17» -> «Samsung Galaxy A17»
                m = re.search(r"(?i)(iphone|ipad|macbook[\w-]*)", h)
                pretty = _pretty_model(m.group(1) if m else h, brand, keep_dash=kind in ("camera", "printer"))
            else:
                pretty = model
            return DeviceInfo(kind=kind, brand=brand, model=pretty, sure=True)
    return None


# ---------- 2. подсказки роутера (класс DHCP и т. п.) ----------
def from_router_fields(raw: dict) -> DeviceInfo | None:
    for k, v in (raw or {}).items():
        if not re.search(r"(?i)vendor|class|option60|devtype|devicetype|hosttype|ostype", k):
            continue
        s = str(v).lower()
        if not s:
            continue
        if "android" in s:
            return DeviceInfo(kind="phone", model="Android-устройство")
        if "msft" in s or "windows" in s:
            return DeviceInfo(kind="desktop", model="Компьютер Windows")
        for word, kind in (("phone", "phone"), ("pad", "tablet"), ("tablet", "tablet"), ("laptop", "laptop"),
                           ("notebook", "laptop"), ("pc", "desktop"), ("tv", "tv"), ("print", "printer")):
            if word in s:
                return DeviceInfo(kind=kind)
    return None


# ---------- 3. производитель по MAC ----------
VENDOR_RULES: list[tuple[str, str, str]] = [
    # (часть названия в базе IEEE, коротко, вероятный тип; "pc" — ноутбук по Wi‑Fi / ПК по кабелю)
    ("apple", "Apple", ""),
    ("samsung", "Samsung", "phone"),
    ("xiaomi", "Xiaomi", "phone"), ("beijing xiaomi", "Xiaomi", "phone"),
    ("huawei", "Huawei", "phone"), ("honor", "Honor", "phone"),
    ("guangdong oppo", "OPPO", "phone"), ("oppo", "OPPO", "phone"), ("realme", "realme", "phone"),
    ("vivo mobile", "vivo", "phone"), ("oneplus", "OnePlus", "phone"),
    ("motorola", "Motorola", "phone"), ("hmd global", "Nokia", "phone"), ("transsion", "Tecno/Infinix", "phone"),
    ("zte", "ZTE", "phone"), ("meizu", "Meizu", "phone"), ("google", "Google", ""),
    ("intel", "Intel", "pc"), ("realtek", "Realtek", "pc"), ("liteon", "Lite-On", "pc"), ("lite-on", "Lite-On", "pc"),
    ("azurewave", "AzureWave", "pc"), ("hon hai", "Foxconn", "pc"), ("cloud network technology", "Foxconn", "pc"),
    ("chicony", "Chicony", "pc"), ("qualcomm atheros", "Qualcomm", "pc"), ("mediatek", "MediaTek", "pc"),
    ("dell", "Dell", "pc"), ("hewlett", "HP", "pc"), ("hp inc", "HP", "pc"), ("lenovo", "Lenovo", "pc"),
    ("asustek", "ASUS", "pc"), ("acer", "Acer", "pc"), ("micro-star", "MSI", "pc"), ("giga-byte", "Gigabyte", "pc"),
    ("asrock", "ASRock", "pc"), ("microsoft", "Microsoft", "pc"), ("raspberry", "Raspberry Pi", "desktop"),
    ("espressif", "Espressif", "iot"), ("tuya", "Tuya", "iot"), ("shenzhen", "", ""),
    ("tp-link", "TP-Link", "network"), ("mikrotik", "MikroTik", "network"), ("ubiquiti", "Ubiquiti", "network"),
    ("zyxel", "Zyxel", "network"), ("keenetic", "Keenetic", "network"), ("cisco", "Cisco", "network"),
    ("d-link", "D-Link", "network"), ("netgear", "Netgear", "network"), ("mercusys", "Mercusys", "network"),
    ("sony interactive", "Sony PlayStation", "console"), ("nintendo", "Nintendo", "console"),
    ("lg electronics", "LG", "tv"), ("tcl", "TCL", "tv"), ("hisense", "Hisense", "tv"), ("skyworth", "Skyworth", "tv"),
    ("seiko epson", "Epson", "printer"), ("canon", "Canon", "printer"), ("brother", "Brother", "printer"),
    ("kyocera", "Kyocera", "printer"), ("xerox", "Xerox", "printer"), ("ricoh", "Ricoh", "printer"),
    ("pantum", "Pantum", "printer"), ("hikvision", "Hikvision", "camera"), ("dahua", "Dahua", "camera"),
    ("ezviz", "EZVIZ", "camera"), ("uniview", "Uniview", "camera"), ("hanwha", "Hanwha", "camera"),
    ("axis communications", "Axis", "camera"), ("tiandy", "Tiandy", "camera"), ("reolink", "Reolink", "camera"),
    ("imou", "Imou", "camera"),
    ("amazon", "Amazon", "speaker"), ("yandex", "Яндекс", "speaker"),
]


PC_BRANDS = {"Dell", "HP", "Lenovo", "ASUS", "Acer", "MSI", "Microsoft", "Gigabyte", "ASRock"}


def is_random_mac(mac: str) -> bool:
    """Локально назначенный («случайный») MAC: второй символ 2, 6, A или E."""
    m = re.sub(r"[^0-9A-Fa-f]", "", mac or "")
    return len(m) >= 2 and int(m[1], 16) & 0x2 == 0x2


_vendor_cache: dict[str, str] = {}


def vendor_org(mac: str) -> str:
    if EUI is None or is_random_mac(mac):
        return ""
    key = re.sub(r"[^0-9A-F]", "", mac.upper())[:6]
    if key in _vendor_cache:
        return _vendor_cache[key]
    try:
        org = EUI(mac).oui.registration().org
    except Exception:  # noqa: BLE001 — производителя нет в базе
        org = ""
    _vendor_cache[key] = org
    return org


def short_vendor(org: str) -> tuple[str, str]:
    low = (org or "").lower()
    for part, short, kind in VENDOR_RULES:
        if part in low:
            return short, kind
    if not org:
        return "", ""
    name = re.sub(r"(?i)[,.]?\s*(co\.?,?\s*ltd\.?|inc\.?|corp(oration)?\.?|corporate|limited|ltd\.?|gmbh|llc|s\.a\.|"
                  r"technologies|technology|electronics|communications?|international|pte\.?).*$", "", org).strip(" ,.")
    return (name.title() if name.isupper() else name), ""


# ---------- всё вместе ----------
def identify(name: str, mac: str, conn: str = "", raw: dict | None = None) -> DeviceInfo:
    info = from_name(name) or from_router_fields(raw or {}) or DeviceInfo()
    info.random_mac = is_random_mac(mac)
    org = vendor_org(mac)
    vshort, vkind = short_vendor(org)
    info.vendor = vshort
    wired = conn == "Кабель"
    if info.kind == "unknown" and vkind:
        info.kind = ("desktop" if wired else "laptop") if vkind == "pc" else vkind
    # Intel, Realtek и т. п. делают только сетевые платы — это не марка устройства
    if not info.brand and vshort and (vkind != "pc" or vshort in PC_BRANDS):
        info.brand = vshort
    if info.kind == "unknown" and info.random_mac and not wired:
        info.kind = "phone"          # так прячутся современные смартфоны (iOS/Android)
    if not info.model:
        label = KINDS.get(info.kind, "Устройство")
        info.model = f"{label} {info.brand}".strip() if info.brand else (label if info.kind != "unknown" else "")
    return info


# ---------- ручные правки ----------
class Overrides:
    """Имя и тип, заданные пользователем: %LOCALAPPDATA%\\FM-IT\\Router\\devices.json."""

    def __init__(self, path: Path | None = None):
        self.path = path or Path(os.environ.get("LOCALAPPDATA", Path.home())) / "FM-IT" / "Router" / "devices.json"
        self._lock = threading.Lock()
        try:
            self.data: dict[str, dict] = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            self.data = {}

    def get(self, mac: str) -> dict:
        return self.data.get(mac.upper(), {})

    def set(self, mac: str, name: str | None, kind: str | None) -> None:
        with self._lock:
            o = {k: v for k, v in self.get(mac).items() if k not in ("name", "kind")}
            if name and name.strip():
                o["name"] = name.strip()[:60]
            if kind in KINDS and kind != "unknown":
                o["kind"] = kind
            self._put(mac, o)

    def set_trusted(self, mac: str, on: bool) -> None:
        """Доверенное устройство — ему раздаём новый пароль Wi‑Fi после смены."""
        with self._lock:
            o = dict(self.get(mac))
            if on:
                o["trusted"] = True
            else:
                o.pop("trusted", None)
            self._put(mac, o)

    def trusted(self, mac: str) -> bool:
        return bool(self.get(mac).get("trusted"))

    def _put(self, mac: str, o: dict) -> None:
        if o:
            self.data[mac.upper()] = o
        else:
            self.data.pop(mac.upper(), None)
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.path.with_suffix(".tmp")
            tmp.write_text(json.dumps(self.data, ensure_ascii=False, indent=1), encoding="utf-8")
            os.replace(tmp, self.path)
        except OSError:
            pass

    def apply(self, mac: str, router_name: str, info: DeviceInfo) -> tuple[str, DeviceInfo]:
        o = self.get(mac)
        if o.get("kind"):
            info.kind, info.sure = o["kind"], True
            # подпись «Телефон Samsung» была собрана из типа — пересобираем под новый тип
            if not info.model or any(info.model.startswith(lbl) for lbl in KINDS.values()):
                info.model = KINDS[o["kind"]] + (f" {info.brand}" if info.brand else "")
        return o.get("name") or router_name, info
