"""Обновления FM Router из релизов GitHub.

Новая версия = новый релиз в репозитории с файлом «FM Router Setup <версия>.exe».
Программа скачивает установщик, сверяет размер и SHA-256 (GitHub отдаёт его у каждого файла)
и запускает его в режиме обновления: он ставит новую версию и снова открывает программу.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import tempfile
import threading
import urllib.error
import urllib.request
from pathlib import Path

REPO = "fmitsamarkand/FM-Router"
API = f"https://api.github.com/repos/{REPO}/releases/latest"
UA = "FM-Router-updater"


def _ver(s: str) -> tuple[int, ...]:
    return tuple(int(x) for x in re.findall(r"\d+", s or "")[:4]) or (0,)


def _get(url: str, timeout: int = 10):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/vnd.github+json"})
    return urllib.request.urlopen(req, timeout=timeout)


class Updater:
    def __init__(self, current: str):
        self.current = current
        self.release: dict | None = None
        self.state = {"stage": "idle", "done": 0, "total": 0, "error": ""}
        self._lock = threading.Lock()

    # ---------- проверка ----------
    def check(self) -> dict:
        if REPO.startswith("OWNER/"):
            raise RuntimeError("Адрес обновлений ещё не настроен.")
        try:
            with _get(API) as r:
                rel = json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 404:
                raise RuntimeError("На GitHub пока нет ни одной версии FM Router.") from e
            if e.code in (403, 429):
                raise RuntimeError("GitHub временно ограничил проверки с вашего интернета "
                                   "(не больше 60 в час). Попробуйте через час.") from e
            raise RuntimeError(f"GitHub ответил ошибкой {e.code}.") from e
        except OSError as e:
            raise RuntimeError("Нет связи с GitHub — проверьте интернет.") from e
        latest = rel.get("tag_name", "").lstrip("vV")
        asset = next((a for a in rel.get("assets", [])
                      if a.get("name", "").lower().endswith(".exe") and "setup" in a.get("name", "").lower()), None)
        self.release = {"version": latest, "asset": asset, "notes": rel.get("body") or "",
                        "page": rel.get("html_url", "")}
        newer = _ver(latest) > _ver(self.current) and asset is not None
        return {"current": self.current, "latest": latest, "newer": newer,
                "notes": self.release["notes"][:4000], "page": self.release["page"],
                "size": asset.get("size", 0) if asset else 0}

    # ---------- скачивание и установка ----------
    def start_install(self) -> None:
        if not self.release or not self.release.get("asset"):
            raise RuntimeError("Сначала проверьте обновления.")
        with self._lock:
            if self.state["stage"] in ("download", "verify"):
                return
            self.state = {"stage": "download", "done": 0, "total": self.release["asset"].get("size", 0), "error": ""}
        threading.Thread(target=self._download, daemon=True).start()

    def _download(self) -> None:
        a = self.release["asset"]
        folder = Path(tempfile.gettempdir()) / "FM Router update"
        folder.mkdir(exist_ok=True)
        path = folder / re.sub(r'[\\/:*?"<>|]+', "_", a["name"])
        try:
            h = hashlib.sha256()
            with _get(a["browser_download_url"], timeout=30) as r, open(path, "wb") as f:
                while chunk := r.read(256 * 1024):
                    f.write(chunk)
                    h.update(chunk)
                    self.state["done"] += len(chunk)
            self.state["stage"] = "verify"
            if a.get("size") and path.stat().st_size != a["size"]:
                raise RuntimeError("Файл скачался не полностью. Попробуйте ещё раз.")
            digest = (a.get("digest") or "").lower()
            if digest.startswith("sha256:") and digest[7:] != h.hexdigest():
                raise RuntimeError("Скачанный файл повреждён (не совпала контрольная сумма).")
            self.state.update(stage="ready", path=str(path))
        except Exception as e:  # noqa: BLE001
            path.unlink(missing_ok=True)
            self.state.update(stage="error", error=str(e) if isinstance(e, RuntimeError) else f"Не удалось скачать: {e}")

    def launch(self) -> None:
        """Запускает установщик в режиме обновления. Программу после этого нужно закрыть."""
        path = self.state.get("path")
        if self.state.get("stage") != "ready" or not path or not os.path.exists(path):
            raise RuntimeError("Обновление ещё не скачано.")
        # cwd — папка загрузки, а не папка программы: иначе установщик не сможет её обновить
        subprocess.Popen([path, "--update"], close_fds=True, cwd=os.path.dirname(path))
