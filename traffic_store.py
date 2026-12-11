"""Учёт трафика FM Router: скорость «сейчас» и расход по дням.

Роутер отдаёт только накопленные счётчики байт по каждому устройству (с момента
включения статистики или перезагрузки). Программа сама:
  * считает скорость — по разнице счётчиков между двумя опросами;
  * копит расход по дням в файле %LOCALAPPDATA%\\FM-IT\\Router\\traffic.json.
Если программа была закрыта, трафик за это время засчитывается в день, когда
программу открыли снова (счётчик роутера при этом не теряется).
Если роутер перезагрузили или сбросили статистику, счётчик начинается с нуля —
это распознаётся, и расход не теряется и не удваивается.
"""
from __future__ import annotations

import json
import os
import threading
import time
from datetime import date, timedelta
from pathlib import Path

KEEP_DAYS = 62


def default_path() -> Path:
    base = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "FM-IT" / "Router"
    return base / "traffic.json"


class TrafficStore:
    def __init__(self, path: Path | None = None):
        self.path = path or default_path()
        self._lock = threading.Lock()
        self._prev: dict[str, tuple[float, dict]] = {}   # MAC -> (время, счётчики) — для скорости
        self.data = {"last": {}, "days": {}, "names": {}}
        try:
            loaded = json.loads(self.path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                self.data.update({k: loaded.get(k, {}) for k in ("last", "days", "names")})
        except (OSError, ValueError):
            pass

    def _save(self) -> None:
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.path.with_suffix(".tmp")
            tmp.write_text(json.dumps(self.data, ensure_ascii=False), encoding="utf-8")
            tmp.replace(self.path)
        except OSError:
            pass

    @staticmethod
    def _delta(now: int | None, before: int | None) -> int:
        if now is None:
            return 0
        if before is None or now < before:      # первый раз или счётчик сброшен
            return now if before is not None else 0
        return now - before

    def update(self, entries: list[dict], names: dict[str, str], today: date | None = None) -> None:
        """entries — из FMRouter.traffic()["entries"]; names — {MAC: имя устройства}."""
        today = today or date.today()
        key = today.isoformat()
        t = time.time()
        with self._lock:
            day = self.data["days"].setdefault(key, {})
            for e in entries:
                mac = e["mac"]
                if names.get(mac):
                    self.data["names"][mac] = names[mac]
                last = self.data["last"].get(mac)
                cur = {"total": e.get("total"), "down": e.get("down"), "up": e.get("up")}
                if last is not None:
                    d = day.setdefault(mac, {"total": 0, "down": 0, "up": 0})
                    for k in ("total", "down", "up"):
                        d[k] += self._delta(cur[k], last.get(k))
                self.data["last"][mac] = cur

                prev = self._prev.get(mac)
                rate = {"total": None, "down": None, "up": None}
                if prev and 0 < t - prev[0] <= 180:
                    dt = t - prev[0]
                    for k in rate:
                        if cur[k] is not None and prev[1].get(k) is not None and cur[k] >= prev[1][k]:
                            rate[k] = (cur[k] - prev[1][k]) / dt
                if rate["total"] is None and e.get("curr_rate") is not None:
                    rate["total"] = e["curr_rate"]
                e["rate"] = rate
                self._prev[mac] = (t, cur)

            cutoff = (today - timedelta(days=KEEP_DAYS)).isoformat()
            for k in [k for k in self.data["days"] if k < cutoff]:
                del self.data["days"][k]
            self._save()

    def usage(self, days: int, today: date | None = None) -> dict[str, dict]:
        """Расход за последние `days` дней (включая сегодня): {MAC: {total, down, up}}."""
        today = today or date.today()
        start = (today - timedelta(days=days - 1)).isoformat()
        out: dict[str, dict] = {}
        with self._lock:
            for k, per in self.data["days"].items():
                if k < start:
                    continue
                for mac, v in per.items():
                    o = out.setdefault(mac, {"total": 0, "down": 0, "up": 0})
                    for f in o:
                        o[f] += v.get(f, 0)
        return out

    def daily(self, days: int, today: date | None = None) -> list[dict]:
        """Сумма по всем устройствам за каждый из последних `days` дней (по порядку)."""
        today = today or date.today()
        res = []
        with self._lock:
            for i in range(days - 1, -1, -1):
                d = today - timedelta(days=i)
                per = self.data["days"].get(d.isoformat(), {})
                res.append({"date": d.isoformat(), "total": sum(v.get("total", 0) for v in per.values())})
        return res

    def name(self, mac: str) -> str:
        return self.data["names"].get(mac, "")

    def since(self) -> str | None:
        days = sorted(self.data["days"])
        return days[0] if days else None
