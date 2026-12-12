"""
FM Router — модемы на чипах Realtek/ZXIC с веб-сервером «Boa» (оптические модемы провайдера,
например 3434G4R / APTTEK). Их админка устроена не так, как у TP-Link:

  * вход — обычная форма /boaform/admin/formLogin: пароль в base64 (encodePassword),
    плюс контрольная сумма всех полей формы (postSecurityFlag), как в common.js модема;
  * данные лежат на страницах .asp — в таблицах или в JavaScript.

Названия страниц у разных прошивок разные, поэтому после входа программа сама обходит меню
админки (только чтение, никаких команд) и ищет на страницах MAC-адреса, имена сетей и т. п.

Сейчас для этих модемов работает: вход, модель, список устройств, сети Wi‑Fi (и их пароль, если
модем его показывает). Изменения (пароль/имя сети, блокировка) включаются, когда по отчёту
«Проверка связи» видно, как устроены формы именно этой прошивки, — менять настройки вслепую нельзя.
"""
from __future__ import annotations

import base64
import html
import re
import threading
from collections import deque
from urllib.parse import quote, urljoin, urlsplit

import requests

from router_api import Device, FMRouter, RouterError, Snapshot, WifiNet

MAC_RE = re.compile(r"(?i)(?<![0-9a-f:-])([0-9a-f]{2}(?:[:-][0-9a-f]{2}){5})(?![0-9a-f:-])")
IP_RE = re.compile(r"(?<![\d.])((?:25[0-5]|2[0-4]\d|1?\d?\d)(?:\.(?:25[0-5]|2[0-4]\d|1?\d?\d)){3})(?![\d.])")
LINK_RE = re.compile(r"""["'(=\s]((?:/|\.\./|\./)?[A-Za-z0-9_./-]+\.(?:asp|htm|html|js))(?:\?[^"'\s<>)]*)?["'\s)>]""")
TAG_RE = re.compile(r"<[^>]+>")

# Ссылки, которые нельзя открывать даже на чтение: это команды или опасные страницы
NO_GO = ("boaform", "logout", "reboot", "reset", "restore", "upgrade", "factory", "default",
         "backup", "save", "commit", "apply", "ping", "trace", "diag")

NOT_YET = ("Для этого роутера (модем Realtek/Boa) изменение настроек пока не включено.\n"
           "Запустите «Проверка связи» и пришлите «Отчёт проверки.txt» — по нему функция будет добавлена.")


def is_boa(host: str, timeout: float = 5) -> bool:
    """Модем с админкой на Boa: сервер «Boa» или переадресация на /admin/login.asp."""
    try:
        r = requests.get(host.rstrip("/") + "/", timeout=timeout, allow_redirects=False)
    except requests.RequestException:
        return False
    return "boa" in r.headers.get("Server", "").lower() or "/admin/login.asp" in r.headers.get("Location", "")


# ---------- форма как в браузере: кодирование и контрольная сумма (common.js → postTableEncrypt) ----------
def js_uri(value: str) -> str:
    """encodeURIComponent + замены из common.js (! ' ( ) ~ кодируются, пробел — «+»)."""
    return quote(str(value), safe="-_.*").replace("%20", "+")


def js_name(name: str) -> str:
    return name.replace("[", "%5B").replace("]", "%5D")


def _i32(x: int) -> int:
    x &= 0xFFFFFFFF
    return x - (1 << 32) if x & 0x80000000 else x


def post_checksum(encoded: str) -> int:
    """Контрольная сумма строки «имя=значение&…» — побайтно как в JavaScript модема."""
    csum, i, n = 0, 0, len(encoded)
    c = [ord(ch) for ch in encoded]
    while i < n:
        if i + 4 > n:
            if i < n:
                csum += _i32(c[i] << 24)
            if i + 1 < n:
                csum += _i32(c[i + 1] << 16)
            if i + 2 < n:
                csum += _i32(c[i + 2] << 8)
            break
        csum += _i32(c[i] << 24) + _i32(c[i + 1] << 16) + _i32(c[i + 2] << 8) + c[i + 3]
        i += 4
    t = _i32(csum)
    csum = (t & 0xFFFF) + (t >> 16)
    csum = _i32(csum) & 0xFFFF
    return (~csum) & 0xFFFF


def form_body(fields: list[tuple[str, str]]) -> str:
    """Тело POST в порядке полей формы + postSecurityFlag (последним, как отправляет браузер)."""
    enc = "".join(f"{js_name(k)}={js_uri(v)}&" for k, v in fields)
    return enc + f"postSecurityFlag={post_checksum(enc)}"


# ---------- разбор страниц ----------
def text_of(fragment: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(TAG_RE.sub(" ", fragment))).strip()


def norm_mac(mac: str) -> str:
    return mac.replace("-", ":").upper()


def _looks_like_value(s: str) -> bool:
    """Ячейка таблицы, которая не может быть именем устройства."""
    s = s.strip()
    if not s or MAC_RE.fullmatch(s) or IP_RE.fullmatch(s):
        return True
    if re.fullmatch(r"[\d\s:.,/%-]+|\d+\s*(s|sec|min|сек|мин)\.?", s, re.I):
        return True
    return s.lower() in ("-", "n/a", "none", "unknown", "lan", "wlan", "wan", "yes", "no", "on", "off")


def rows_with_mac(page: str) -> list[dict]:
    """Строки (таблицы или JavaScript), где есть MAC-адрес: {mac, ip, name, text}."""
    chunks = re.split(r"(?i)<tr[\s>]", page) if re.search(r"(?i)<td", page) else []
    chunks += [ln for ln in page.splitlines() if "<td" not in ln.lower()]
    out = []
    for ch in chunks:
        m = MAC_RE.search(ch)
        if not m:
            continue
        ip = IP_RE.search(ch)
        name = ""
        cells = [text_of(c) for c in re.findall(r"(?is)<td[^>]*>(.*?)(?=<td|</tr|$)", ch)]
        for cell in cells:
            if not _looks_like_value(cell):
                name = cell
                break
        if not name:
            js = re.search(r"""(?i)(?:host_?name|devname|dev_name|name)["']?\s*[:,=]\s*["']([^"']{1,64})["']""", ch)
            if js and not _looks_like_value(js.group(1)):
                name = js.group(1)
        out.append({"mac": norm_mac(m.group(1)), "ip": ip.group(1) if ip else "", "name": name[:64],
                    "text": text_of(ch)[:200]})
    return out


def input_value(page: str, *names: str) -> tuple[str, str] | None:
    """Значение поля формы <input name=…> (или переменной JS с таким именем): (имя, значение)."""
    for nm in names:
        for tag in re.findall(r"(?is)<input\b[^>]*>", page):
            n = re.search(r"""(?i)\bname\s*=\s*["']?([^"'\s>]+)""", tag)
            if n and n.group(1).lower() == nm.lower():
                v = re.search(r"""(?is)\bvalue\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>]+))""", tag)
                return n.group(1), html.unescape(next((g for g in v.groups() if g is not None), "") if v else "")
        js = re.search(rf"""(?i)\b{re.escape(nm)}\s*[:=]\s*["']([^"']*)["']""", page)
        if js:
            return nm, html.unescape(js.group(1))
    return None


def checkbox_on(page: str, name: str) -> bool | None:
    for tag in re.findall(r"(?is)<input\b[^>]*>", page):
        n = re.search(r"""(?i)\bname\s*=\s*["']?([^"'\s>]+)""", tag)
        if n and n.group(1).lower() == name.lower() and re.search(r"(?i)type\s*=\s*[\"']?checkbox", tag):
            return bool(re.search(r"(?i)\bchecked\b", tag))
    return None


def labeled(page: str, *labels: str) -> str:
    """Значение из таблицы «Подпись | значение» (страница состояния)."""
    rows = re.split(r"(?i)<tr[\s>]", page)
    for row in rows:
        cells = [text_of(c) for c in re.findall(r"(?is)<td[^>]*>(.*?)(?=<td|</tr|$)", row)]
        for i, cell in enumerate(cells[:-1]):
            low = cell.lower().rstrip(": ")
            if any(low == lb or low.startswith(lb) for lb in labels) and cells[i + 1]:
                return cells[i + 1][:60]
    return ""


class BoaRouter(FMRouter):
    """Модем Realtek/ZXIC с админкой на Boa. Интерфейс тот же, что у FMRouter."""

    MAX_PAGES = 70

    def __init__(self, host: str, username: str, password: str, timeout: int = 15):
        super().__init__(host, username, password, timeout)
        self._s: requests.Session | None = None
        self.pages: dict[str, str] = {}      # адрес страницы -> HTML (после обхода меню)
        self.page_errors: dict[str, str] = {}
        self.title = ""                      # подпись модели со страницы входа
        self._lock = threading.RLock()

    # ---------- вход ----------
    def _get(self, path: str, **kw) -> requests.Response:
        url = path if path.startswith("http") else urljoin(self.host + "/", path.lstrip("/"))
        return self._s.get(url, timeout=self._timeout, **kw)

    @staticmethod
    def _decode(r: requests.Response) -> str:
        for enc in ("utf-8", "gb18030", "cp1251"):
            try:
                return r.content.decode(enc)
            except UnicodeDecodeError:
                continue
        return r.content.decode("utf-8", errors="replace")

    def login(self) -> str:
        bad = sorted({ch for ch in self._password if ord(ch) > 126 or ord(ch) < 32})
        if bad:
            # проверяем до отправки, чтобы не тратить попытку входа (модем блокирует после нескольких ошибок)
            cyr = any("Ѐ" <= ch <= "ӿ" for ch in bad)
            raise RouterError("В пароле есть " + ("русские буквы" if cyr else "необычные символы")
                              + f" ({' '.join(repr(c) for c in bad)}). Пароль модема — только латиница и цифры: "
                              "переключите раскладку на английскую и введите пароль заново.")
        if self._password != self._password.strip():
            raise RouterError("В начале или в конце пароля стоит пробел — уберите его и повторите.")
        with self._lock:
            self._s = requests.Session()
            self._s.headers["User-Agent"] = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) FM-Router"
            try:
                page = self._decode(self._get("/admin/login.asp"))
                t = re.search(r'id="my_span"[^>]*>([^<]{1,40})<', page)
                self.title = t.group(1).strip() if t else ""
                fields = [("challenge", ""), ("username", self.username), ("save", "Login"),
                          ("encodePassword", base64.b64encode(self._password.encode("latin-1", "replace")).decode()),
                          ("submit-url", "/admin/login.asp")]
                r = self._s.post(urljoin(self.host + "/", "boaform/admin/formLogin"), data=form_body(fields),
                                 headers={"Content-Type": "application/x-www-form-urlencoded",
                                          "Referer": self.host + "/admin/login.asp"},
                                 timeout=self._timeout, allow_redirects=False)
                answer = text_of(self._decode(r))
                home = self._get("/", allow_redirects=False)
            except requests.RequestException as e:
                self._s = None
                raise RouterError(self._explain(e)) from e
            # после удачного входа главная страница больше не отправляет на login.asp
            if "login.asp" in home.headers.get("Location", ""):
                self._s = None
                low = answer.lower()
                if any(w in low for w in ("another", "already", "other user", "logged in", "занят")):
                    raise RouterError("Модем занят: в админку уже вошли с другого устройства. "
                                      "Выйдите там (или подождите 5 минут) и повторите.")
                if any(w in low for w in ("lock", "too many", "times")):
                    raise RouterError("Модем временно запретил вход после нескольких ошибок. Подождите и повторите.\n"
                                      + answer[:200])
                err = re.search(r"(?i)error\s*:?\s*([^<{};]{1,120})", answer)
                raise RouterError("Неверный логин или пароль администратора модема."
                                  + (f"\nОтвет модема: {err.group(1).strip()}" if err else
                                     (f"\nОтвет модема: {answer[:200]}" if answer else "")))
            self.pages, self.page_errors = {}, {}
            return self.username

    def logout(self) -> None:
        with self._lock:
            self._s = None

    def _need(self) -> requests.Session:
        if self._s is None:
            raise RouterError("Нет входа в роутер. Войдите заново.")
        return self._s

    # ---------- обход меню админки (только чтение) ----------
    def crawl(self, force: bool = False) -> dict[str, str]:
        """Открывает страницы, на которые ссылается админка, и запоминает их HTML."""
        with self._lock:
            self._need()
            if self.pages and not force:
                return self.pages
            pages, errors = {}, {}
            host = urlsplit(self.host).netloc
            queue = deque(["/", "/index.asp", "/admin/index.asp", "/status.asp"])
            seen = set(queue)
            while queue and len(pages) + len(errors) < self.MAX_PAGES:
                path = queue.popleft()
                try:
                    r = self._get(path, allow_redirects=True)
                except requests.RequestException as e:
                    errors[path] = type(e).__name__
                    continue
                if "login.asp" in r.url:
                    if path == "/":
                        raise RouterError("Модем закрыл сессию. Войдите заново.")
                    errors[path] = "просит вход"
                    continue
                if r.status_code != 200:
                    errors[path] = f"код {r.status_code}"
                    continue
                body = self._decode(r)
                pages[urlsplit(r.url).path or path] = body
                for link in LINK_RE.findall(body):
                    url = urljoin(r.url, link)
                    sp = urlsplit(url)
                    p = sp.path
                    if sp.netloc != host or p in seen or any(w in p.lower() for w in NO_GO):
                        continue
                    if p.lower().endswith((".js",)) and any(lib in p.lower() for lib in ("jquery", "md5", "base64", "crypt")):
                        continue
                    seen.add(p)
                    queue.append(p)
            self.pages, self.page_errors = pages, errors
            return pages

    def refresh(self) -> None:
        """Перечитывает только страницы с данными (устройства, Wi‑Fi), не обходя меню заново."""
        with self._lock:
            if not self.pages:
                self.crawl()
                return
            words = self.DEVICE_PAGES + self.WIFI_DEVICE_PAGES + self.WIFI_PAGES
            for path in [p for p in self.pages if any(w in p.lower() for w in words)]:
                try:
                    r = self._get(path, allow_redirects=True)
                except requests.RequestException:
                    continue
                if "login.asp" in r.url:
                    raise RouterError("Модем закрыл сессию. Войдите заново.")
                if r.status_code == 200:
                    self.pages[path] = self._decode(r)

    def _find_pages(self, *words: str) -> list[tuple[str, str]]:
        return [(p, b) for p, b in self.crawl().items() if any(w in p.lower() for w in words)]

    # ---------- сведения ----------
    def info(self) -> dict:
        model = hw = sw = ""
        for _, body in self._find_pages("status", "device", "info", "index"):
            model = model or labeled(body, "device model", "model", "product", "device name", "device type", "модель")
            hw = hw or labeled(body, "hardware version", "hardware", "hw version", "версия оборудования")
            sw = sw or labeled(body, "software version", "firmware version", "firmware", "sw version", "версия по")
        return {"modelName": model or (f"Модем {self.title}" if self.title else "Модем Realtek (Boa)"),
                "hardwareVersion": hw, "softwareVersion": sw}

    # ---------- устройства ----------
    DEVICE_PAGES = ("dhcp", "client", "arp", "device", "host", "lan", "stat", "sta", "user", "access")
    WIFI_DEVICE_PAGES = ("wlstatbl", "sta_info", "station", "assoc", "wlan_sta", "wifi_client", "wlclient")

    def devices(self, blocked_macs: set[str] | None = None) -> list[Device]:
        blocked_macs = blocked_macs or set()
        found: dict[str, dict] = {}
        wifi_macs: set[str] = set()
        for path, body in self.crawl().items():
            low = path.lower()
            if not any(w in low for w in self.DEVICE_PAGES + self.WIFI_DEVICE_PAGES):
                continue
            is_wifi = any(w in low for w in self.WIFI_DEVICE_PAGES)
            for row in rows_with_mac(body):
                mac = row["mac"]
                if mac in ("00:00:00:00:00:00", "FF:FF:FF:FF:FF:FF"):
                    continue
                d = found.setdefault(mac, {"mac": mac, "ip": "", "name": "", "pages": []})
                d["ip"] = d["ip"] or row["ip"]
                d["name"] = d["name"] or row["name"]
                d["pages"].append(path)
                if is_wifi:
                    wifi_macs.add(mac)
        me = self.my_ip()
        gw = urlsplit(self.host).hostname or ""
        out = []
        for mac, d in found.items():
            if d["ip"] == gw:
                continue          # сам модем
            out.append(Device(name=d["name"] or "Без имени", ip=d["ip"], mac=mac,
                              conn="Wi‑Fi" if mac in wifi_macs else "?", active=True,
                              blocked=mac in blocked_macs, is_me=bool(me) and d["ip"] == me, raw=d))
        out.sort(key=lambda x: (not x.is_me, x.name.lower()))
        return out

    # ---------- Wi‑Fi ----------
    WIFI_PAGES = ("wlbasic", "wlan_basic", "wlanbasic", "wifi", "wireless", "wlan", "ssid", "wl")
    PSK_NAMES = ("pskValue", "psk", "wpapsk", "wpaPsk", "pskvalue", "KeyPassphrase", "wpa_psk", "key")

    def wifi(self) -> list[WifiNet]:
        nets: list[WifiNet] = []
        seen = set()
        psk = None
        for path, body in self._find_pages(*self.WIFI_PAGES):
            psk = psk or input_value(body, *self.PSK_NAMES)
        for path, body in self._find_pages(*self.WIFI_PAGES):
            ssid = input_value(body, "ssid", "SSID", "wlanSsid", "ssid0", "essid")
            if not ssid or not ssid[1] or ssid[1] in seen:
                continue
            seen.add(ssid[1])
            low = body.lower()
            band = "5 ГГц" if ("5g" in path.lower() or "wlan1" in path.lower()) else (
                "2.4 ГГц" if ("2.4" in low or "2.4g" in low) else "Wi‑Fi")
            raw = {"page": path, "ssidField": ssid[0]}
            hide = checkbox_on(body, "hiddenSSID")
            if hide is not None:
                raw["hiddenSSID"] = "1" if hide else "0"
            dis = checkbox_on(body, "wlanDisabled")
            if psk and psk[1] and set(psk[1]) != {"*"}:
                raw[psk[0]] = psk[1]
            nets.append(WifiNet(band=band, ssid=ssid[1], enabled=not dis if dis is not None else True,
                                stack=f"boa:{path}", raw=raw))
        return nets

    @staticmethod
    def password_field(net: WifiNet) -> str | None:
        for k in net.raw:
            if k.lower() in {n.lower() for n in BoaRouter.PSK_NAMES}:
                return k
        return None

    def _fresh(self, net: WifiNet) -> WifiNet:
        self.refresh()
        return next((n for n in self.wifi() if n.stack == net.stack), net)

    # ---------- изменения: после отчёта ----------
    def set_wifi_password(self, net: WifiNet, new_password: str) -> None:
        err = self.check_password(new_password)
        if err:
            raise RouterError(err)
        raise RouterError(NOT_YET)

    def set_wifi_hidden(self, net: WifiNet, hidden: bool) -> None:
        raise RouterError(NOT_YET)

    def set_wifi_enabled(self, net: WifiNet, enabled: bool) -> None:
        raise RouterError(NOT_YET)

    def set_wifi_ssid(self, net: WifiNet, ssid: str) -> None:
        raise RouterError(NOT_YET)

    def block(self, dev: Device) -> str:
        raise RouterError(NOT_YET)

    def unblock(self, mac: str) -> None:
        raise RouterError(NOT_YET)

    def block_rules(self):
        raise RouterError(NOT_YET)

    def acl_enabled(self):
        return None

    def set_traffic_stats(self, on: bool) -> None:
        raise RouterError(NOT_YET)

    def traffic(self, ip_to_mac: dict[str, str] | None = None) -> dict:
        return {"enabled": None, "interval": 10, "source": "none", "entries": [],
                "error": "Статистика трафика для этого роутера пока недоступна."}

    def snapshot(self) -> Snapshot:
        with self._lock:
            self.refresh()
            devs = self.devices()
            nets = self.wifi()
        return Snapshot(devs, nets, None, None,
                        "Блокировка устройств для этого роутера появится после «Проверки связи».")
