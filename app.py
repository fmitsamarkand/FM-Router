"""FM Router — управление рабочим роутером TP-Link XC220-G3v. Интерфейс в стиле FM IT.

Окно — pywebview (WebView2), как у других программ FM IT. Если WebView2 недоступен,
запускается простой запасной интерфейс (app_classic.py).
"""
from __future__ import annotations

import os
import sys
import threading
from pathlib import Path

from router_api import FMRouter, RouterError
from traffic_store import TrafficStore
from device_id import KINDS, Overrides, identify
from wifi_share import copy_png, qr_card_png, qr_svg, save_png, update_windows_profile

APP = "FM Router"
from fm_install import VERSION  # версия — одна на программу, установщик и релиз
APP_ID = "FMIT.Router"

try:
    import keyring
except ImportError:  # программа работает и без него
    keyring = None


def base_dir() -> Path:
    return Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))


WEB = base_dir() / "web"


def _kr_get(key: str) -> str | None:
    if not keyring:
        return None
    try:
        return keyring.get_password(APP, key)
    except Exception:  # noqa: BLE001
        return None


def _kr_set(key: str, value: str | None) -> None:
    if not keyring:
        return
    try:
        if value is None:
            keyring.delete_password(APP, key)
        else:
            keyring.set_password(APP, key, value)
    except Exception:  # noqa: BLE001
        pass


def link_of(conn: str) -> dict:
    """Как подключено: кабель (LAN) или Wi‑Fi, диапазон и гостевая сеть."""
    if conn == "Кабель":
        return {"link": "lan", "link_label": "LAN · кабель"}
    if conn.startswith("Гость"):
        return {"link": "guest", "link_label": "Wi‑Fi · гостевая " + conn.split()[-1] + " ГГц"}
    if conn.startswith("Wi"):
        return {"link": "wifi", "link_label": "Wi‑Fi · " + conn.split()[-1] + " ГГц"}
    return {"link": "unknown", "link_label": "неизвестно"}


class Api:
    """Методы, которые вызывает интерфейс (window.pywebview.api.*).
    Каждый возвращает {"ok": true, ...} или {"ok": false, "error": "текст"}.
    Пароль администратора в интерфейс не передаётся — он остаётся здесь."""

    def __init__(self):
        self.router: FMRouter | None = None
        self.devices: dict[str, object] = {}
        self.nets: dict[str, object] = {}
        self._store = TrafficStore()
        self._overrides = Overrides()
        self._updater = None
        self._install_on_exit = False
        self._launched = False
        self._window = None

    def _device_dict(self, d) -> dict:
        info = identify(d.name, d.mac, d.conn, d.raw)
        name, info = self._overrides.apply(d.mac, d.name, info)
        return {"name": name, "router_name": d.name, "ip": d.ip, "mac": d.mac, "conn": d.conn,
                "active": d.active, "blocked": d.blocked, "me": d.is_me,
                "custom": bool(self._overrides.get(d.mac)), "trusted": self._overrides.trusted(d.mac),
                **link_of(d.conn), **info.to_dict()}

    def set_device_info(self, mac: str, name: str, kind: str):
        def work():
            self._overrides.set(mac, name, kind)
            return {"message": "Сохранено."}
        return self._wrap(work)

    def set_trusted(self, mac: str, on: bool):
        def work():
            self._overrides.set_trusted(mac, bool(on))
            return {"message": "Добавлено в доверенные." if on else "Убрано из доверенных."}
        return self._wrap(work)

    def share_wifi(self, stack: str, password: str):
        """После смены пароля: обновить сеть на этом ПК и выдать QR-код для телефонов.
        Пароль приходит из интерфейса (его только что ввели) и нигде не сохраняется."""
        def work():
            net = self.nets.get(stack)
            if net is None:
                raise RouterError("Сеть не найдена. Обновите список.")
            pc = update_windows_profile(net.ssid, password)
            return {"ssid": net.ssid, "band": net.band, "qr": qr_svg(net.ssid, password, bool(net.hidden)), "pc": pc}
        return self._wrap(work)

    @staticmethod
    def _wrap(fn):
        try:
            return {"ok": True, **(fn() or {})}
        except RouterError as e:
            return {"ok": False, "error": str(e)}
        except Exception as e:  # noqa: BLE001
            return {"ok": False, "error": f"Непредвиденная ошибка: {e}"}

    # ---------- вход ----------
    def saved(self):
        host = "192.168.1.1"
        return {"ok": True, "version": VERSION, "host": host,
                "user": _kr_get(f"user@{host}") or "admin",
                "has_password": bool(_kr_get(f"pwd@{host}"))}

    def login(self, host: str, user: str, password: str, remember: bool):
        def work():
            h = (host or "192.168.1.1").strip()
            pwd = password or _kr_get(f"pwd@{h}") or ""
            if not pwd:
                raise RouterError("Введите пароль администратора.")
            r = FMRouter(h, user or "admin", pwd)
            used = r.login()
            if remember:
                _kr_set(f"user@{h}", used)
                _kr_set(f"pwd@{h}", pwd)
            else:
                _kr_set(f"user@{h}", None)
                _kr_set(f"pwd@{h}", None)
            self.router = r
            model = ""
            try:
                info = r.info()
                model = " ".join(x for x in (info.get("modelName", ""), info.get("hardwareVersion", "")) if x)
            except Exception:  # noqa: BLE001
                pass
            return {"user": used, "host": h, "model": model or "TP-Link XC220-G3v"}
        return self._wrap(work)

    def logout(self):
        r, self.router = self.router, None
        if r:
            r.logout()
        return {"ok": True}

    # ---------- данные ----------
    def snapshot(self):
        def work():
            s = self._r().snapshot()
            self.devices = {d.mac: d for d in s.devices}
            self.nets = {n.stack: n for n in s.wifi}
            return {
                "devices": [self._device_dict(d) for d in s.devices],
                "kinds": KINDS,
                "wifi": [{"band": n.band, "ssid": n.ssid, "enabled": n.enabled, "stack": n.stack,
                          "hidden": n.hidden} for n in s.wifi],
                "rules": None if s.rules is None else [{"name": r.name, "mac": r.mac} for r in s.rules],
                "acl": s.acl_enabled,
                "rules_error": s.rules_error,
            }
        return self._wrap(work)

    # ---------- действия ----------
    def block(self, mac: str):
        def work():
            d = self.devices.get(mac)
            if d is None:
                raise RouterError("Устройство не найдено. Обновите список.")
            return {"message": self._r().block(d)}
        return self._wrap(work)

    def unblock(self, mac: str):
        return self._wrap(lambda: (self._r().unblock(mac), {"message": "Устройство разблокировано."})[1])

    def set_wifi_password(self, stack: str, password: str):
        def work():
            net = self.nets.get(stack)
            if net is None:
                raise RouterError("Сеть не найдена. Обновите список.")
            self._r().set_wifi_password(net, password)
            return {"message": f"Пароль сети «{net.ssid}» изменён."}
        return self._wrap(work)

    def _current(self, stack: str):
        """Сеть и её текущий пароль — каждый раз заново из роутера, нигде не храним."""
        r = self._r()
        net = next((n for n in r.wifi() if n.stack == stack), None)
        if net is None:
            raise RouterError("Сеть не найдена. Обновите список.")
        self.nets[stack] = net
        key = r.password_field(net)
        pwd = str(net.raw.get(key, "")) if key else ""
        if not pwd or set(pwd) <= {"*"}:
            raise RouterError("Роутер не показывает текущий пароль этой сети.")
        return net, pwd

    def wifi_password(self, stack: str):
        """Текущий пароль сети — только по нажатию «глаза»."""
        return self._wrap(lambda: {"password": self._current(stack)[1]})

    # ---------- QR-код сети: показать, сохранить, скопировать ----------
    def wifi_qr(self, stack: str):
        def work():
            net, pwd = self._current(stack)
            return {"ssid": net.ssid, "band": net.band, "qr": qr_svg(net.ssid, pwd, bool(net.hidden))}
        return self._wrap(work)

    def save_qr(self, stack: str):
        def work():
            net, pwd = self._current(stack)
            path = save_png(qr_card_png(net.ssid, pwd, net.band, bool(net.hidden)), net.ssid)
            return {"message": f"Картинка сохранена: Загрузки\\{path.name}"}
        return self._wrap(work)

    def copy_qr(self, stack: str):
        def work():
            net, pwd = self._current(stack)
            copy_png(qr_card_png(net.ssid, pwd, net.band, bool(net.hidden)))
            return {"message": "Картинка скопирована — вставьте её в чат через Ctrl+V."}
        return self._wrap(work)

    # ---------- скрыть сеть / сменить имя ----------
    def set_wifi_hidden(self, stack: str, hidden: bool):
        def work():
            if stack not in self.nets:
                raise RouterError("Сеть не найдена. Обновите список.")
            net = self._r()._fresh(self.nets[stack])
            self._r().set_wifi_hidden(net, bool(hidden))
            return {"message": f"Сеть «{net.ssid}» скрыта." if hidden else f"Сеть «{net.ssid}» снова видна."}
        return self._wrap(work)

    def set_wifi_enabled(self, stack: str, enabled: bool):
        def work():
            if stack not in self.nets:
                raise RouterError("Сеть не найдена. Обновите список.")
            net = self._r()._fresh(self.nets[stack])
            self._r().set_wifi_enabled(net, bool(enabled))
            return {"message": f"Сеть «{net.ssid}» ({net.band}) включена." if enabled
                    else f"Сеть «{net.ssid}» ({net.band}) выключена."}
        return self._wrap(work)

    def set_wifi_ssid(self, stack: str, ssid: str):
        def work():
            net = self.nets.get(stack)
            if net is None:
                raise RouterError("Сеть не найдена. Обновите список.")
            old = net.ssid
            self._r().set_wifi_ssid(net, ssid)
            return {"message": f"Сеть «{old}» теперь называется «{ssid}»."}
        return self._wrap(work)

    # ---------- трафик ----------
    def traffic(self, period: str = "today"):
        def work():
            r = self._r()
            if not self.devices:
                self.devices = {d.mac: d for d in r.devices()}
            ip_to_mac = {d.ip: d.mac for d in self.devices.values() if d.ip}
            names = {d.mac: d.name for d in self.devices.values()}
            t = r.traffic(ip_to_mac)
            self._store.update(t["entries"], names)

            days = {"today": 1, "7": 7, "30": 30}.get(period)
            used = self._store.usage(days) if days else {}
            rows = []
            seen = set()
            for e in t["entries"]:
                mac = e["mac"]
                seen.add(mac)
                d = self.devices.get(mac)
                u = used.get(mac) if days else {"total": e.get("total") or 0, "down": e.get("down"), "up": e.get("up")}
                if d is not None:
                    base = self._device_dict(d)
                else:
                    info = identify(self._store.name(mac), mac)
                    name, info = self._overrides.apply(mac, self._store.name(mac) or "Без имени", info)
                    base = {"mac": mac, "name": name, "ip": e.get("ip", ""), "conn": "", "active": False,
                            "me": False, **link_of(""), **info.to_dict()}
                rows.append({**base, "rate": e.get("rate", {}), "used": u or {"total": 0, "down": 0, "up": 0}})
            if days:  # устройства, которых сейчас нет в счётчиках роутера, но расход за период был
                for mac, u in used.items():
                    if mac not in seen and u.get("total"):
                        info = identify(self._store.name(mac), mac)
                        name, info = self._overrides.apply(mac, self._store.name(mac) or "Без имени", info)
                        rows.append({"mac": mac, "name": name, "ip": "", "conn": "", "active": False, "me": False,
                                     **link_of(""), **info.to_dict(), "rate": {}, "used": u})
            return {"enabled": t["enabled"], "source": t["source"], "error": t["error"],
                    "period": period, "rows": rows, "since": self._store.since(),
                    "daily": self._store.daily(30 if period == "30" else 7)}
        return self._wrap(work)

    def set_traffic_stats(self, on: bool):
        def work():
            self._r().set_traffic_stats(bool(on))
            return {"message": "Статистика трафика включена." if on else "Статистика трафика выключена."}
        return self._wrap(work)

    # ---------- обновления ----------
    def check_update(self):
        return self._wrap(self._upd().check)

    def install_update(self):
        return self._wrap(lambda: (self._upd().start_install(), {})[1])

    def update_status(self):
        s = dict(self._upd().state)
        s.pop("path", None)
        return {"ok": True, **s}

    def finish_update(self):
        """Запустить скачанный установщик и закрыть программу — он поставит новую версию и откроет её."""
        def work():
            self._upd().launch()
            self._launched = True
            threading.Thread(target=self._quit, daemon=True).start()
            return {}
        return self._wrap(work)

    def update_on_exit(self, on: bool = True):
        """Поставить скачанное обновление, когда программу закроют (без повторного запуска)."""
        self._install_on_exit = bool(on)
        return {"ok": True}

    def _install_if_pending(self) -> None:
        if not self._install_on_exit or self._launched or self._updater is None:
            return
        try:
            self._updater.launch(relaunch=False)
            self._launched = True
        except Exception:  # noqa: BLE001 — не скачано — поставится в другой раз
            pass

    def _quit(self):
        import time
        time.sleep(0.8)
        self.logout()
        if self._window is not None:
            self._window.destroy()

    def _upd(self):
        if self._updater is None:
            from updater import Updater
            self._updater = Updater(VERSION)
        return self._updater

    def check_password(self, password: str):
        return {"ok": True, "error": FMRouter.check_password(password or "")}

    def _r(self) -> FMRouter:
        if self.router is None:
            raise RouterError("Сначала войдите в роутер.")
        return self.router


def _set_app_id():
    try:
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_ID)
    except Exception:  # noqa: BLE001
        pass


def run_webview() -> None:
    import webview

    api = Api()
    _set_app_id()
    os.environ.setdefault("WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS", "--disable-features=ElasticOverscroll")
    window = webview.create_window(
        f"{APP} {VERSION}", str(WEB / "index.html"), js_api=api,
        width=1180, height=780, min_size=(940, 620), background_color="#040806", text_select=False,
    )

    def on_closing():
        # Выходим из админки, иначе роутер какое-то время не пустит в неё с другого устройства
        t = threading.Thread(target=api.logout, daemon=True)
        t.start()
        t.join(2)

    window.events.closing += on_closing
    api._window = window
    icon = WEB / "img" / "icon.ico"
    data = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "FM-IT" / "Router" / "webview"
    webview.start(gui="edgechromium", private_mode=False, storage_path=str(data),
                  icon=str(icon) if icon.is_file() else None)
    api._install_if_pending()   # окно закрыто — ставим скачанное обновление, если оно ждёт


def main() -> None:
    if "--uninstall" in sys.argv:  # так программу удаляет Windows («Параметры → Приложения»)
        import fm_install
        fm_install.uninstall(quiet="--quiet" in sys.argv)
        return
    if os.environ.get("FMIT_UI", "").lower() != "classic":
        try:
            run_webview()
            return
        except Exception as e:  # noqa: BLE001
            print(f"Окно FM IT недоступно ({e}), открываю запасной интерфейс.", file=sys.stderr)
    import app_classic
    app_classic.App().mainloop()


if __name__ == "__main__":
    main()
