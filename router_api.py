"""
FM Router — связь с роутером TP-Link XC220-G3v (прошивка Aginet, модель данных TR-181).
Модемы Realtek/ZXIC с админкой на Boa обслуживает boa_router.BoaRouter: его выбирает сам FMRouter(...).

Как роутер общается с админкой (проверено на самом роутере 11.12.2026):
  * ключ шифрования берётся с адреса /cgi/getGDPRParm;
  * вход и все команды идут на /cgi_gdpr?9 в виде JSON, зашифрованного RSA + AES-CBC:
        {"data":{"stack":"...","pstack":"...", поля}, "operation":"gl", "oid":"DEV2_HOST_ENTRY"}
  * это протокол «EX» из открытой библиотеки tplinkrouterc6u (класс TPLinkEXClient):
    из неё берём вход и шифрование, а команды формируем сами.
"""
from __future__ import annotations

import json
import re
import socket
import threading
import time
from dataclasses import dataclass, field

from tplinkrouterc6u import TPLinkEXClient

ROOT = "0,0,0,0,0,0"

# Операции JSON-протокола (как в веб-админке роутера)
GET, SET, ADD, DEL, GL, GS = "go", "so", "add", "del", "gl", "gs"

# X_TP_LanConnType -> как показать подключение
CONN_TYPES = {
    "0": "Кабель",
    "1": "Wi‑Fi 2.4",
    "2": "Гость 2.4",
    "3": "Wi‑Fi 5",
    "4": "Гость 5",
}

# Номер радиомодуля в stack объекта DEV2_ADT_WIFI_COMMON -> диапазон
BANDS = {"1": "2.4 ГГц", "2": "5 ГГц", "3": "6 ГГц"}

# Некоторые прошивки Aginet отдают объект, только если перед этим открыта
# «его» страница админки. Если данных нет, открываем страницу и пробуем ещё раз.
PAGE_HINTS = {
    "DEV2_HOST_ENTRY": ["main/networkMap.htm"],
    "DEV2_ADT_WIFI_COMMON": ["main/networkMap.htm", "main/wirelessBasic.htm"],
    "DEV2_FIREWALL": ["main/accessControl.htm"],
    "DEV2_FW_CHAIN": ["main/accessControl.htm"],
    "DEV2_FW_CHAIN_RULE": ["main/accessControl.htm"],
}

SECRET_WORDS = ("psk", "key", "pass", "pwd", "secret")


class RouterError(Exception):
    pass


@dataclass
class Device:
    name: str
    ip: str
    mac: str
    conn: str
    active: bool
    blocked: bool = False
    is_me: bool = False
    raw: dict = field(default_factory=dict)


@dataclass
class WifiNet:
    band: str
    ssid: str
    enabled: bool
    stack: str
    raw: dict = field(default_factory=dict)

    @property
    def hidden(self) -> bool | None:
        """Скрыта ли сеть; None — прошивка не отдала такое поле."""
        f = hide_field(self.raw)
        if not f:
            return None
        key, inverted = f
        on = str(self.raw.get(key, "")).lower() in ("1", "true", "on", "yes")
        return (not on) if inverted else on


def hide_field(raw: dict) -> tuple[str, bool] | None:
    """Поле «скрыть сеть» в DEV2_ADT_WIFI_COMMON. Название в разных прошивках своё, поэтому ищем.
    Возвращает (поле, inverted): inverted=True — поле значит «показывать» (1 = видна)."""
    keys = sorted(raw, key=lambda k: (not k.lower().startswith("primary"), len(k)))  # основная сеть, не гостевая
    for k in keys:
        low = k.lower()
        if "guest" in low or "iot" in low or "mlo" in low:
            continue
        if re.search(r"hid(e|den)", low):
            return k, False
        if re.search(r"advert|broadcast|bcast", low):
            return k, True
    return None
    name: str
    mac: str
    stack: str


@dataclass
class Snapshot:
    devices: list[Device]
    wifi: list[WifiNet]
    rules: list[BlockRule] | None   # None — чёрный список прочитать не удалось
    acl_enabled: bool | None
    rules_error: str = ""


def as_list(value) -> list[dict]:
    if value is None:
        return []
    if isinstance(value, dict):
        return [value]
    return [v for v in value if isinstance(v, dict)]


def is_secret(key: str) -> bool:
    k = key.lower()
    return any(w in k for w in SECRET_WORDS)


def mask(obj: dict) -> dict:
    """Копия объекта без паролей — для отчётов и логов."""
    return {k: ("***" if is_secret(k) and v else v) for k, v in obj.items()}


class FMRouter:
    def __new__(cls, host: str = "", username: str = "", password: str = "", timeout: int = 15):
        # Другой роутер: оптический модем Realtek/ZXIC с админкой на Boa — свой способ подключения
        if cls is FMRouter:
            h = (host or "").strip() or "192.168.1.1"
            h = (h if h.startswith("http") else "http://" + h).rstrip("/")
            if boa_router.is_boa(h):
                return super().__new__(boa_router.BoaRouter)
        return super().__new__(cls)

    def __init__(self, host: str, username: str, password: str, timeout: int = 15):
        host = host.strip() or "192.168.1.1"
        if not host.startswith("http"):
            host = "http://" + host
        self.host = host.rstrip("/")
        self.username = username.strip() or "admin"
        self._password = password
        self._timeout = timeout
        self._c: TPLinkEXClient | None = None
        self._lock = threading.RLock()

    # ---------- вход ----------
    def login(self) -> str:
        """Входит в роутер. Возвращает логин, с которым вход удался.

        На прошивках Aginet учётная запись администратора часто называется
        не «admin», а «user». Если пароль не подошёл к «admin», пробуем «user»
        (и наоборот) — всего не больше двух попыток, чтобы роутер не заблокировал вход.
        """
        names = [self.username]
        if self.username in ("admin", "user"):
            names.append("user" if self.username == "admin" else "admin")
        last = None
        with self._lock:
            for name in names:
                c = TPLinkEXClient(self.host, self._password, name, timeout=self._timeout)
                try:
                    c.authorize()
                except Exception as e:  # noqa: BLE001
                    last = e
                    # Эта прошивка на неверный пароль отвечает «$.ret=0», но не выдаёт ключ сессии
                    # (token) — библиотека падает на AssertionError. Считаем это неверным паролем.
                    if isinstance(e, AssertionError) or "wrong" in str(e).lower() or "71233" in str(e):
                        continue          # неверный логин/пароль — пробуем второй логин
                    raise RouterError(self._explain(e)) from e
                self._c = c
                self.username = name
                return name
        raise RouterError("Неверный логин или пароль администратора роутера.\n"
                          "После нескольких неудачных попыток роутер может временно запретить вход — "
                          "тогда подождите несколько минут.") from last

    @staticmethod
    def _explain(e: Exception) -> str:
        s = str(e)
        if "Max retries" in s or "timed out" in s.lower() or "ConnectionError" in type(e).__name__:
            return "Роутер не отвечает. Проверьте, что компьютер подключён к рабочей сети."
        if "71234" in s or "Generic error" in s:
            return "Роутер отклонил вход. Возможно, в админку уже вошли с другого устройства — выйдите там и повторите."
        return f"Не удалось войти в роутер: {s[:300]}"

    def logout(self) -> None:
        with self._lock:
            if self._c is not None:
                try:
                    self._c.logout()
                except Exception:  # noqa: BLE001
                    pass
                self._c = None

    # ---------- низкий уровень ----------
    def _send(self, op: str, oid: str, stack: str, pstack: str, fields: dict):
        payload = {"data": {"stack": stack, "pstack": pstack, **fields}, "operation": op, "oid": oid}
        body = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
        url = self._c._get_url("cgi_gdpr?9")
        code, text = self._c._request(url, data_str=body, encrypt=True)
        return code, (text or "").replace("\r", "").replace("\n", "").replace("\t", "")

    def act(self, op: str, oid: str, stack: str = ROOT, pstack: str = ROOT,
            attrs: list[str] | dict | None = None):
        """Одна команда роутеру. attrs: список имён полей (для чтения) или словарь (для записи).
        Возвращает поле "data" ответа: dict, list или None."""
        if isinstance(attrs, dict):
            fields = {k: str(v) for k, v in attrs.items()}
        else:
            fields = {k: "" for k in (attrs or [])}

        with self._lock:
            if self._c is None:
                self.login()
            try:
                code, text = self._send(op, oid, stack, pstack, fields)
            except Exception:  # noqa: BLE001  — сессия могла истечь: входим заново один раз
                code, text = -1, ""
            expired = code in (-1, 401, 403) or (code == 200 and text and not text.startswith(("{", "[")))
            if expired:
                self.login()
                code, text = self._send(op, oid, stack, pstack, fields)
            if code != 200:
                raise RouterError(f"Роутер ответил кодом {code} на команду {op} {oid}.")
            if not text:
                return None
            try:
                answer = json.loads(text)
            except ValueError as e:
                raise RouterError(f"Непонятный ответ роутера на {op} {oid}: {text[:200]}") from e

        if isinstance(answer, dict):
            err = answer.get("errorcode", answer.get("errCode", 0))
            if str(err) not in ("0", "", "None") or answer.get("success") is False:
                raise RouterError(f"Роутер отказал в команде {op} {oid} (код {err}).")
            return answer.get("data")
        return answer

    def read(self, op: str, oid: str, stack: str = ROOT, pstack: str = ROOT, attrs=None):
        """Чтение с повтором через страницу админки, если роутер вернул пусто."""
        data = self.act(op, oid, stack, pstack, attrs)
        if data is None:
            for page in PAGE_HINTS.get(oid, []):
                try:
                    with self._lock:
                        self._c._request(f"{self.host}/{page}", method="GET")
                except Exception:  # noqa: BLE001
                    continue
                data = self.act(op, oid, stack, pstack, attrs)
                if data is not None:
                    break
        return data

    # ---------- сведения о роутере ----------
    def info(self) -> dict:
        d = self.read(GET, "DEV2_DEV_INFO", attrs=["modelName", "hardwareVersion", "softwareVersion"])
        return as_list(d)[0] if as_list(d) else {}

    # ---------- устройства ----------
    def my_ip(self) -> str:
        """IP этого компьютера в сети роутера."""
        try:
            hostname = self.host.split("//", 1)[1].split(":")[0].split("/")[0]
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect((hostname, 80))
            ip = s.getsockname()[0]
            s.close()
            return ip
        except OSError:
            return ""

    def devices(self, blocked_macs: set[str] | None = None) -> list[Device]:
        # Все поля записи: кроме имени/IP/MAC прошивка может отдавать подсказки о типе устройства
        data = self.read(GL, "DEV2_HOST_ENTRY")
        if not as_list(data):
            data = self.read(GL, "DEV2_HOST_ENTRY",
                             attrs=["hostName", "IPAddress", "physAddress", "active", "X_TP_LanConnType"])
        blocked_macs = blocked_macs or set()
        me = self.my_ip()
        out = []
        for d in as_list(data):
            mac = d.get("physAddress", "").upper()
            if not mac:
                continue
            out.append(Device(
                name=d.get("hostName", "") or "Без имени",
                ip=d.get("IPAddress", ""),
                mac=mac,
                conn=CONN_TYPES.get(str(d.get("X_TP_LanConnType", "")), "?"),
                active=str(d.get("active", "0")) == "1",
                blocked=mac in blocked_macs,
                is_me=bool(me) and d.get("IPAddress") == me,
                raw=d,
            ))
        out.sort(key=lambda x: (not x.is_me, not x.active, x.name.lower()))
        return out

    # ---------- Wi-Fi ----------
    @staticmethod
    def _pick(raw: dict, *keys: str, default=""):
        for k in keys:
            if k in raw:
                return raw[k]
        return default

    def wifi(self) -> list[WifiNet]:
        nets = []
        for w in as_list(self.read(GL, "DEV2_ADT_WIFI_COMMON")):
            stack = w.get("stack", "")
            band = BANDS.get(stack.split(",")[0] if stack else "")
            if not band:
                continue
            nets.append(WifiNet(
                band=band,
                ssid=str(self._pick(w, "primarySSID", "SSID", "ssid")),
                enabled=str(self._pick(w, "primaryEnable", "enable", default="0")) == "1",
                stack=stack,
                raw=w,
            ))
        return nets

    @staticmethod
    def check_password(pwd: str) -> str | None:
        if not 8 <= len(pwd) <= 63:
            return "Пароль Wi‑Fi должен быть от 8 до 63 символов."
        if not all(32 < ord(c) < 127 for c in pwd):
            return "Только латинские буквы, цифры и символы, без пробелов."
        return None

    @staticmethod
    def password_field(net: WifiNet) -> str | None:
        for k in ("primaryPSK", "primaryPskKey", "primaryPassword", "PSK", "preSharedKey", "KeyPassphrase"):
            if k in net.raw:
                return k
        return None

    def set_wifi_password(self, net: WifiNet, new_password: str) -> None:
        err = self.check_password(new_password)
        if err:
            raise RouterError(err)
        key = self.password_field(net)
        if not key:
            raise RouterError("Не нашёл в роутере поле пароля Wi‑Fi. Запустите «Проверка связи» "
                              "и пришлите отчёт Claude.")
        self.act(SET, "DEV2_ADT_WIFI_COMMON", net.stack, ROOT, {key: new_password})

    def _fresh(self, net: WifiNet) -> WifiNet:
        return next((n for n in self.wifi() if n.stack == net.stack), net)

    def set_wifi_hidden(self, net: WifiNet, hidden: bool) -> None:
        f = hide_field(net.raw)
        if not f:
            raise RouterError("Роутер не показал настройку «скрыть сеть». Запустите «Проверка связи» "
                              "и пришлите отчёт Claude — подстрою программу.")
        key, inverted = f
        self.act(SET, "DEV2_ADT_WIFI_COMMON", net.stack, ROOT, {key: "0" if hidden == inverted else "1"})
        if self._fresh(net).hidden != hidden:
            raise RouterError("Роутер принял команду, но сеть не изменилась. Проверьте в админке роутера.")

    def set_wifi_enabled(self, net: WifiNet, enabled: bool) -> None:
        """Включить/выключить сеть (как в TP-Link: primaryEnable в DEV2_ADT_WIFI_COMMON)."""
        v = "1" if enabled else "0"
        attrs = {"primaryEnable": v}
        # при включении поднимаем и общий «enable» этого диапазона, если прошивка его отдаёт и он выключен
        if enabled and "enable" in net.raw and str(net.raw.get("enable")) != "1":
            attrs["enable"] = v
        self.act(SET, "DEV2_ADT_WIFI_COMMON", net.stack, ROOT, attrs)
        for _ in range(3):              # радио поднимается не мгновенно
            if self._fresh(net).enabled == enabled:
                return
            time.sleep(1.5)
        raise RouterError(
            "Роутер принял команду, но сеть осталась " + ("выключенной" if enabled else "включённой") + ". "
            "Возможно, Wi‑Fi отключён кнопкой Wi‑Fi на корпусе роутера или по расписанию "
            "(админка → «Беспроводной режим» → «Расписание»).")

    @staticmethod
    def check_ssid(ssid: str) -> str | None:
        if not ssid.strip():
            return "Введите имя сети."
        if len(ssid.encode("utf-8")) > 32:
            return "Имя сети не длиннее 32 байт (латиница — 32 символа, кириллица — 16)."
        if ssid != ssid.strip():
            return "Имя сети не должно начинаться или заканчиваться пробелом."
        return None

    def set_wifi_ssid(self, net: WifiNet, ssid: str) -> None:
        err = self.check_ssid(ssid)
        if err:
            raise RouterError(err)
        key = next((k for k in ("primarySSID", "SSID", "ssid") if k in net.raw), None)
        if not key:
            raise RouterError("Не нашёл в роутере поле имени сети. Пришлите Claude «Отчёт проверки.txt».")
        self.act(SET, "DEV2_ADT_WIFI_COMMON", net.stack, ROOT, {key: ssid})
        if self._fresh(net).ssid != ssid:
            raise RouterError("Роутер принял команду, но имя сети не изменилось. Проверьте в админке роутера.")

    # ---------- блокировка (Security → Access Control, чёрный список) ----------
    def firewall(self) -> dict:
        d = self.read(GET, "DEV2_FIREWALL")
        return as_list(d)[0] if as_list(d) else {}

    def chains(self) -> list[dict]:
        return as_list(self.read(GL, "DEV2_FW_CHAIN", attrs=["name"]))

    def _black_chain_stack(self) -> str:
        for ch in self.chains():
            if ch.get("name") == "ACCESSCTL_BLACK":
                return ch["stack"]
        raise RouterError("Не нашёл в роутере чёрный список (ACCESSCTL_BLACK).")

    def raw_rules(self, chain_stack: str | None = None) -> list[dict]:
        chain_stack = chain_stack or self._black_chain_stack()
        return as_list(self.read(GS, "DEV2_FW_CHAIN_RULE", ROOT, chain_stack))

    def block_rules(self) -> list[BlockRule]:
        return [BlockRule(r.get("X_TP_RuleName", "") or r.get("description", ""),
                          r.get("X_TP_SourceMACAddress", "").upper(), r["stack"])
                for r in self.raw_rules() if r.get("X_TP_SourceMACAddress")]

    def acl_enabled(self) -> bool | None:
        fw = self.firewall()
        if "X_TP_EnableACL" not in fw:
            return None
        return str(fw.get("X_TP_EnableACL")) == "1"

    def block(self, dev: Device) -> str:
        """Добавляет устройство в чёрный список. Режим контроля доступа программа
        не трогает (чтобы случайно не включить «белый список» и не отключить всех)."""
        if dev.is_me:
            raise RouterError("Нельзя заблокировать компьютер, с которого вы управляете роутером.")
        chain = self._black_chain_stack()
        if dev.mac in {r.mac for r in self.block_rules()}:
            return f"«{dev.name}» уже в чёрном списке."
        name = re.sub(r"[^A-Za-z0-9_-]", "_", dev.name)[:30] or "FM_block"
        self.act(ADD, "DEV2_FW_CHAIN_RULE", ROOT, chain, {
            "enable": "1", "X_TP_RuleType": "2", "X_TP_RuleName": name,
            "X_TP_SourceType": "2", "X_TP_SourceMACAddress": dev.mac, "target": "Drop",
        })
        if dev.mac not in {r.mac for r in self.block_rules()}:
            raise RouterError("Роутер принял команду, но устройство не появилось в чёрном списке.")
        msg = f"«{dev.name}» добавлен в чёрный список."
        if self.acl_enabled() is False:
            msg += ("\n\nВнимание: контроль доступа в роутере выключен, поэтому блокировка "
                    "пока не действует. Включите его один раз в админке: "
                    "Безопасность → Контроль доступа → режим «Чёрный список».")
        return msg

    def unblock(self, mac: str) -> None:
        mac = mac.upper()
        for r in self.block_rules():
            if r.mac == mac:
                self.act(DEL, "DEV2_FW_CHAIN_RULE", r.stack, ROOT)

    # ---------- статистика трафика ----------
    # Страница админки «Статистика трафика»: DEV2_STAT_CFG (вкл/выкл, интервал) и
    # DEV2_STAT_ENTRY (счётчики по каждому IP). Дополнительно — счётчики Wi‑Fi-клиентов
    # (DEV2_WIFI_ASSOC_DEV + DEV2_WIFI_ASSOC_DEV_STAT), где видно направление: скачано / отдано.
    # Названия полей на этой прошивке не проверены, поэтому берём первое найденное из вариантов.
    K_MAC = ("macAddress", "MACAddress", "mac", "physAddress", "associatedDeviceMACAddress")
    K_IP = ("ipAddress", "IPAddress", "ip")
    K_TOTAL = ("totalBytes", "TotalBytes", "bytes", "X_TP_TotalBytes")
    K_CURR = ("currBytes", "CurrBytes", "X_TP_CurrBytes")
    K_DOWN = ("totalRxBytes", "rxBytes", "downBytes", "X_TP_RxBytes", "downloadBytes")
    K_UP = ("totalTxBytes", "txBytes", "upBytes", "X_TP_TxBytes", "uploadBytes")

    @staticmethod
    def _num(raw: dict, keys) -> int | None:
        for k in keys:
            if k in raw and str(raw[k]).strip() not in ("", "None"):
                try:
                    return int(float(str(raw[k]).strip()))
                except ValueError:
                    continue
        return None

    def traffic_config(self) -> dict:
        d = self.read(GET, "DEV2_STAT_CFG")
        cfg = as_list(d)[0] if as_list(d) else {}
        enable_key = next((k for k in ("enable", "Enable", "X_TP_Enable") if k in cfg), None)
        interval = self._num(cfg, ("interval", "Interval", "X_TP_Interval"))
        return {"enabled": (str(cfg.get(enable_key)) == "1") if enable_key else None,
                "enable_key": enable_key, "interval": interval or 10, "raw": cfg}

    def set_traffic_stats(self, on: bool) -> None:
        cfg = self.traffic_config()
        key = cfg["enable_key"] or "enable"
        self.act(SET, "DEV2_STAT_CFG", ROOT, ROOT, {key: "1" if on else "0"})

    def _wifi_client_bytes(self) -> dict[str, dict]:
        """Счётчики Wi‑Fi-клиентов: {MAC: {"down": байт к клиенту, "up": байт от клиента}}."""
        out: dict[str, dict] = {}
        try:
            assoc = as_list(self.act(GL, "DEV2_WIFI_ASSOC_DEV"))
            stats = {s.get("stack"): s for s in as_list(self.act(GL, "DEV2_WIFI_ASSOC_DEV_STAT"))}
        except RouterError:
            return out
        for a in assoc:
            mac = str(next((a[k] for k in self.K_MAC if a.get(k)), "")).upper()
            st = stats.get(a.get("stack"), a)
            sent = self._num(st, ("BytesSent", "bytesSent", "X_TP_BytesSent"))       # роутер → клиент
            recv = self._num(st, ("BytesReceived", "bytesReceived", "X_TP_BytesReceived"))
            if mac and (sent is not None or recv is not None):
                out[mac] = {"down": sent, "up": recv}
        return out

    def traffic(self, ip_to_mac: dict[str, str] | None = None) -> dict:
        """Счётчики трафика по устройствам. Байты — с момента включения статистики
        (или перезагрузки роутера). Скорость считает программа по разнице между опросами."""
        ip_to_mac = ip_to_mac or {}
        with self._lock:
            try:
                cfg = self.traffic_config()
            except RouterError:
                cfg = {"enabled": None, "interval": 10}
            entries: dict[str, dict] = {}
            stat_error = ""
            try:
                for e in as_list(self.read(GL, "DEV2_STAT_ENTRY")):
                    ip = str(next((e[k] for k in self.K_IP if e.get(k)), ""))
                    mac = str(next((e[k] for k in self.K_MAC if e.get(k)), "")).upper() or ip_to_mac.get(ip, "")
                    total = self._num(e, self.K_TOTAL)
                    if not mac or total is None:
                        continue
                    curr = self._num(e, self.K_CURR)
                    entries[mac] = {"mac": mac, "ip": ip, "total": total,
                                    "down": self._num(e, self.K_DOWN), "up": self._num(e, self.K_UP),
                                    "curr_rate": (curr / cfg["interval"]) if curr is not None else None}
            except RouterError as e:
                stat_error = str(e)
            wifi = self._wifi_client_bytes()
        for mac, w in wifi.items():
            e = entries.get(mac)
            if e is None:
                tot = (w["down"] or 0) + (w["up"] or 0)
                entries[mac] = {"mac": mac, "ip": "", "total": tot, "down": w["down"], "up": w["up"],
                                "curr_rate": None, "wifi_only": True}
            else:
                if e["down"] is None:
                    e["down"] = w["down"]
                if e["up"] is None:
                    e["up"] = w["up"]
        source = "stat" if any(not e.get("wifi_only") for e in entries.values()) else ("wifi" if entries else "none")
        return {"enabled": cfg.get("enabled"), "interval": cfg.get("interval", 10),
                "source": source, "entries": list(entries.values()), "error": stat_error}

    # ---------- всё сразу (для окна программы) ----------
    def snapshot(self) -> Snapshot:
        with self._lock:
            rules, acl, err = None, None, ""
            try:
                rules = self.block_rules()
                acl = self.acl_enabled()
            except Exception as e:  # noqa: BLE001  — список устройств нужен даже без чёрного списка
                err = str(e)
            devs = self.devices({r.mac for r in rules or []})
            nets = self.wifi()
        return Snapshot(devs, nets, rules, acl, err)


# в конце файла и модулем, а не именами: boa_router сам берёт отсюда Device, WifiNet и т. п.
import boa_router  # noqa: E402
