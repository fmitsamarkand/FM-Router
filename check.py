"""Проверка связи с роутером: только чтение, в роутере ничего не меняет.

Результат печатается на экран и сохраняется в «Отчёт проверки.txt» рядом с программой.
Пароли Wi‑Fi и другие секреты в отчёт не попадают (заменяются на ***).
"""
import getpass
import json
import traceback
from datetime import datetime
from pathlib import Path

from router_api import (GET, GL, ROOT, FMRouter, as_list, hide_field, mask)

REPORT = Path(__file__).with_name("Отчёт проверки.txt")
lines: list[str] = []


def out(text: str = "") -> None:
    print(text)
    lines.append(text)


def dump(title: str, data, limit: int = 6) -> None:
    items = as_list(data)
    out(f"     {title}: записей {len(items)}")
    for it in items[:limit]:
        out("       " + json.dumps(mask(it), ensure_ascii=False))


def step(name: str, fn):
    try:
        res = fn()
        out(f"[OK] {name}")
        return res
    except Exception as e:  # noqa: BLE001
        out(f"[ОШИБКА] {name}: {e}")
        lines.append("       " + traceback.format_exc().replace("\n", "\n       "))
        return None


out(f"FM Router — проверка связи, {datetime.now():%d.%m.%Y %H:%M}")
host = input("Адрес роутера [192.168.1.1]: ").strip() or "192.168.1.1"
user = input("Логин [admin]: ").strip() or "admin"
pwd = getpass.getpass("Пароль администратора (символы не видны при вводе): ")
r = FMRouter(host, user, pwd)

login_name = step("Вход", r.login)
if login_name:
    out(f"     вошёл с логином «{login_name}»")
    info = step("Модель", r.info)
    if info:
        out(f"     {info.get('modelName')}  железо {info.get('hardwareVersion')}  прошивка {info.get('softwareVersion')}")

    devs = step("Устройства", r.devices)
    for d in devs or []:
        out(f"     {d.name[:28]:28} {d.ip:15} {d.mac:17} {d.conn:9} {'в сети' if d.active else '-'}"
            f"{'  <- этот ПК' if d.is_me else ''}")
    step("Устройства (сырые поля)", lambda: dump("DEV2_HOST_ENTRY", r.act(GL, "DEV2_HOST_ENTRY"), 3))
    from device_id import identify
    out("     Определение типа и модели:")
    for d in devs or []:
        i = identify(d.name, d.mac, d.conn, d.raw)
        out(f"     {d.name[:24]:24} -> {i.kind_label:18} {i.model[:30]:30} MAC: {i.vendor or ('скрытый' if i.random_mac else '?')}")

    nets = step("Wi‑Fi", r.wifi)
    for n in nets or []:
        out(f"     {n.band:7} SSID={n.ssid!r} включена={n.enabled} stack={n.stack} "
            f"поле пароля={r.password_field(n)} скрыта={n.hidden} (поле {hide_field(n.raw)})")
        out(f"       поля: {sorted(n.raw)}")

    step("Межсетевой экран", lambda: dump("DEV2_FIREWALL", r.act(GET, "DEV2_FIREWALL")))
    chains = step("Цепочки правил", r.chains)
    for ch in chains or []:
        out(f"     {ch.get('stack')}  {ch.get('name')}")
    step("Чёрный список", lambda: dump("ACCESSCTL_BLACK", r.raw_rules(), 20))
    for oid in ("DEV2_HOST_ACCESSCONTROL", "DEV2_ACL_CFG", "DEV2_WIFI_ACL", "DEV2_ADT_WIFI_MACTABLE"):
        step(oid, lambda oid=oid: dump(oid, r.act(GL, oid, ROOT, ROOT)))

    # статистика трафика — чтобы подстроить страницу «Трафик» под прошивку
    step("DEV2_STAT_CFG", lambda: dump("DEV2_STAT_CFG", r.act(GET, "DEV2_STAT_CFG")))
    step("DEV2_STAT_ENTRY", lambda: dump("DEV2_STAT_ENTRY", r.act(GL, "DEV2_STAT_ENTRY"), 5))
    step("DEV2_WIFI_ASSOC_DEV", lambda: dump("DEV2_WIFI_ASSOC_DEV", r.act(GL, "DEV2_WIFI_ASSOC_DEV"), 3))
    step("DEV2_WIFI_ASSOC_DEV_STAT", lambda: dump("DEV2_WIFI_ASSOC_DEV_STAT", r.act(GL, "DEV2_WIFI_ASSOC_DEV_STAT"), 3))
    t = step("Трафик (как видит программа)", lambda: r.traffic({d.ip: d.mac for d in devs or []}))
    if t:
        out(f"     включено={t['enabled']} источник={t['source']} записей={len(t['entries'])} ошибка={t['error']!r}")

    r.logout()
    out("[OK] Выход из роутера")

REPORT.write_text("\n".join(lines), encoding="utf-8")
print(f"\nОтчёт сохранён: {REPORT}")
input("Готово. Enter — выход.")
