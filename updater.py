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
            # API GitHub без входа даёт 60 запросов в час на адрес — в офисе за одним интернетом
            # лимит бывает исчерпан. Тогда узнаём версию со страницы релизов — на неё лимит не действует.
            rel = self._fallback()
            if rel is None:
                raise RuntimeError("GitHub временно ограничил проверки с вашего интернета. "
                                   "Попробуйте через час.") from e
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

    @staticmethod
    def _fallback() -> dict | None:
        """Релиз без API: /releases/latest перенаправляет на /releases/tag/v<версия>,
        а файл лежит по постоянному адресу /releases/download/v<версия>/<имя>."""
        try:
            req = urllib.request.Request(f"https://github.com/{REPO}/releases/latest",
                                         headers={"User-Agent": UA}, method="HEAD")
            with urllib.request.urlopen(req, timeout=10) as r:
                m = re.search(r"/releases/tag/([^/?#]+)$", r.geturl())
            if not m:
                return None
            tag = m.group(1)
            ver = tag.lstrip("vV")
            name = f"FM.Router.Setup.{ver}.exe"   # GitHub меняет пробелы в имени файла на точки
            url = f"https://github.com/{REPO}/releases/download/{tag}/{name}"
            req = urllib.request.Request(url, headers={"User-Agent": UA}, method="HEAD")
            with urllib.request.urlopen(req, timeout=15) as r:
                size = int(r.headers.get("Content-Length") or 0)
            digest = ""
            try:  # контрольная сумма лежит рядом отдельным файлом
                with _get(f"https://github.com/{REPO}/releases/download/{tag}/SHA256.txt") as r:
                    m2 = re.search(r"\b([0-9a-f]{64})\b", r.read(4096).decode("ascii", "ignore").lower())
                    digest = "sha256:" + m2.group(1) if m2 else ""
            except OSError:
                pass
            return {"tag_name": tag, "body": "", "html_url": f"https://github.com/{REPO}/releases/tag/{tag}",
                    "assets": [{"name": name, "size": size, "digest": digest, "browser_download_url": url}]}
        except (OSError, ValueError):
            return None

    # ---------- скачивание и установка ----------
    def start_install(self) -> None:
        if not self.release or not self.release.get("asset"):
            raise RuntimeError("Сначала проверьте обновления.")
        with self._lock:
            if self.state["stage"] in ("download", "verify"):
                return
            if (self.state["stage"] == "ready" and self.state.get("version") == self.release["version"]
                    and os.path.exists(self.state.get("path", ""))):
                return  # эта версия уже скачана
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
            self.state.update(stage="ready", path=str(path), version=self.release["version"])
        except Exception as e:  # noqa: BLE001
            path.unlink(missing_ok=True)
            self.state.update(stage="error", error=str(e) if isinstance(e, RuntimeError) else f"Не удалось скачать: {e}")

    def launch(self, relaunch: bool = True) -> None:
        """Запускает установщик в режиме обновления. Программу после этого нужно закрыть.
        relaunch=False — обновление при закрытии программы: поставить тихо и не открывать её снова."""
        path = self.state.get("path")
        if self.state.get("stage") != "ready" or not path or not os.path.exists(path):
            raise RuntimeError("Обновление ещё не скачано.")
        args = [path, "--update"] + ([] if relaunch else ["--no-run"])
        # cwd — папка загрузки, а не папка программы: иначе установщик не сможет её обновить
        subprocess.Popen(args, close_fds=True, cwd=os.path.dirname(path))
