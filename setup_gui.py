"""Установщик FM Router («FM Router Setup.exe»). Внутри — готовая программа (payload.zip)."""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import zipfile
from pathlib import Path

import customtkinter as ctk
from PIL import Image

import fm_install as fi

BG, CARD, LINE = "#040806", "#0b1510", "#1d2e24"
ACCENT, ACCENT_HOVER, INK = "#1fdf64", "#4ff08a", "#041008"
TEXT, MUTED, DIM = "#eef7f1", "#a9bdb1", "#6f8a7b"


def res(name: str) -> Path:
    return Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent)) / name


class Setup(ctk.CTk):
    def __init__(self):
        super().__init__(fg_color=BG)
        ctk.set_appearance_mode("dark")
        self.title(f"Установка {fi.APP} {fi.VERSION}")
        self.geometry("600x430")
        self.resizable(False, False)
        try:
            self.iconbitmap(str(res("icon.ico")))
        except Exception:  # noqa: BLE001
            pass

        card = ctk.CTkFrame(self, fg_color=CARD, corner_radius=28, border_width=1, border_color=LINE)
        card.pack(fill="both", expand=True, padx=18, pady=18)

        head = ctk.CTkFrame(card, fg_color="transparent")
        head.pack(fill="x", padx=28, pady=(26, 6))
        try:
            img = ctk.CTkImage(Image.open(res("icon.png")), size=(64, 64))
            ctk.CTkLabel(head, image=img, text="").pack(side="left")
        except Exception:  # noqa: BLE001
            pass
        titles = ctk.CTkFrame(head, fg_color="transparent")
        titles.pack(side="left", padx=16)
        ctk.CTkLabel(titles, text=fi.APP, text_color=TEXT, font=("Segoe UI Black", 26)).pack(anchor="w")
        ctk.CTkLabel(titles, text=f"FM IT · версия {fi.VERSION}", text_color=ACCENT,
                     font=("Segoe UI Semibold", 13)).pack(anchor="w")

        ctk.CTkLabel(card, text="Управление рабочим роутером TP-Link: устройства, трафик, Wi‑Fi,\n"
                                "QR‑коды для подключения и чёрный список.",
                     text_color=MUTED, font=("Segoe UI", 13), justify="left").pack(anchor="w", padx=30, pady=(8, 14))

        box = ctk.CTkFrame(card, fg_color="#07100b", corner_radius=18, border_width=1, border_color=LINE)
        box.pack(fill="x", padx=28)
        ctk.CTkLabel(box, text="Папка установки", text_color=DIM, font=("Segoe UI Semibold", 11)).pack(anchor="w", padx=16, pady=(10, 0))
        ctk.CTkLabel(box, text=str(fi.INSTALL_DIR), text_color=TEXT, font=("Segoe UI", 12)).pack(anchor="w", padx=16, pady=(0, 10))

        opts = ctk.CTkFrame(card, fg_color="transparent")
        opts.pack(fill="x", padx=30, pady=(14, 0))
        self.v_desk = ctk.BooleanVar(value=True)
        self.v_run = ctk.BooleanVar(value=True)
        for text, var in (("Ярлык на рабочем столе", self.v_desk), ("Запустить после установки", self.v_run)):
            ctk.CTkCheckBox(opts, text=text, variable=var, text_color=TEXT, font=("Segoe UI", 13),
                            fg_color=ACCENT, hover_color=ACCENT_HOVER, checkmark_color=INK, border_color="#3a5446",
                            corner_radius=7).pack(anchor="w", pady=3)

        bottom = ctk.CTkFrame(card, fg_color="transparent")
        bottom.pack(fill="x", side="bottom", padx=28, pady=(0, 24))
        self.status = ctk.CTkLabel(bottom, text="Права администратора не нужны.", text_color=DIM, font=("Segoe UI", 12))
        self.status.pack(anchor="w")
        row = ctk.CTkFrame(bottom, fg_color="transparent")
        row.pack(fill="x", pady=(6, 0))
        self.bar = ctk.CTkProgressBar(row, height=8, corner_radius=4, fg_color="#14221a", progress_color=ACCENT)
        self.bar.set(0)
        self.bar.pack(side="left", fill="x", expand=True, padx=(0, 16))
        self.btn = ctk.CTkButton(row, text="Установить", width=170, height=46, corner_radius=23,
                                 fg_color=ACCENT, hover_color=ACCENT_HOVER, text_color=INK,
                                 font=("Segoe UI Black", 15), command=self.start)
        self.btn.pack(side="right")
        if fi.INSTALL_DIR.joinpath(fi.EXE).exists():
            self.btn.configure(text="Обновить")
            self.status.configure(text="FM Router уже установлен — будет обновлён. Ваши данные сохранятся.")
            self.v_desk.set((fi.desktop_dir() / f"{fi.APP}.lnk").exists())
        if "--no-run" in sys.argv:  # обновление при закрытии программы — снова её не открываем
            self.v_run.set(False)
        if "--update" in sys.argv:  # запущен из программы кнопкой «Обновить» — ставим сразу
            self.after(900, self.start)

    def _wait_closed(self) -> None:
        import time
        for _ in range(20):  # программа сама закрывается после запуска обновления
            if not fi.is_running():
                return
            time.sleep(0.5)
        fi.close_running()
        time.sleep(1)

    # ---------- установка ----------
    def say(self, text: str, progress: float | None = None) -> None:
        self.after(0, lambda: (self.status.configure(text=text, text_color=MUTED),
                               progress is not None and self.bar.set(progress)))

    def start(self) -> None:
        if "--update" in sys.argv:
            self.btn.configure(state="disabled", text="Обновляю…")
            self.say("Жду, пока закроется FM Router…", 0.05)
            threading.Thread(target=lambda: (self._wait_closed(), self.install()), daemon=True).start()
            return
        if fi.is_running():
            from tkinter import messagebox
            if not messagebox.askyesno("FM Router открыт", "Чтобы обновить программу, её нужно закрыть.\nЗакрыть FM Router сейчас?"):
                return
            fi.close_running()
        self.btn.configure(state="disabled", text="Устанавливаю…")
        threading.Thread(target=self.install, daemon=True).start()

    def install(self) -> None:
        try:
            tmp = Path(tempfile.mkdtemp(prefix="fmrouter_setup_"))
            try:
                self.say("Распаковываю файлы…", 0.1)
                with zipfile.ZipFile(res("payload.zip")) as z:
                    names = z.namelist()
                    for i, name in enumerate(names):
                        z.extract(name, tmp)
                        if i % 40 == 0:
                            self.say("Распаковываю файлы…", 0.1 + 0.6 * i / len(names))
                self.say("Копирую в папку программы…", 0.75)
                self._clear(fi.INSTALL_DIR)
                fi.INSTALL_DIR.mkdir(parents=True, exist_ok=True)
                self._copy(tmp / fi.APP, fi.INSTALL_DIR)
            finally:
                shutil.rmtree(tmp, ignore_errors=True)

            exe = fi.INSTALL_DIR / fi.EXE
            self.say("Создаю ярлыки…", 0.85)
            fi.make_shortcut(fi.START_MENU / f"{fi.APP}.lnk", exe)
            desk = fi.desktop_dir() / f"{fi.APP}.lnk"
            if self.v_desk.get():
                fi.make_shortcut(desk, exe)
            else:
                desk.unlink(missing_ok=True)
            self.say("Регистрирую в «Приложениях» Windows…", 0.95)
            fi.register(fi.INSTALL_DIR)
            self.after(0, self.done)
        except Exception as e:  # noqa: BLE001
            self.after(0, lambda err=e: self.fail(err))  # err=e: после except имя e удаляется

    @staticmethod
    def _retry(fn, *args) -> None:
        """Файл может быть ещё занят только что закрытой программой или антивирусом — пробуем несколько раз."""
        for i in range(12):
            try:
                return fn(*args)
            except FileNotFoundError:
                return None
            except PermissionError:
                if i == 11:
                    raise
                time.sleep(0.5)

    def _clear(self, root: Path) -> None:
        """Удаляет старые файлы программы, но саму папку оставляет: её может держать открытой
        другой процесс (например, программа, из которой запущено обновление)."""
        if not root.exists():
            return
        for p in sorted(root.rglob("*"), key=lambda x: len(x.parts), reverse=True):
            if p.is_dir() and not p.is_symlink():
                try:
                    p.rmdir()
                except OSError:
                    pass  # занятая папка не мешает: файлы в ней всё равно заменим
            else:
                self._retry(p.unlink)

    def _copy(self, src: Path, dst: Path) -> None:
        for p in src.rglob("*"):
            t = dst / p.relative_to(src)
            if p.is_dir():
                t.mkdir(parents=True, exist_ok=True)
            else:
                t.parent.mkdir(parents=True, exist_ok=True)
                self._retry(shutil.copy2, p, t)

    def done(self) -> None:
        self.bar.set(1)
        self.status.configure(text="Готово! FM Router есть в меню «Пуск» → FM-IT.", text_color=ACCENT)
        if self.v_run.get():
            subprocess.Popen([str(fi.INSTALL_DIR / fi.EXE)], cwd=str(fi.INSTALL_DIR))
        self.btn.configure(state="normal", text="Готово", command=self.destroy)
        if "--update" in sys.argv:
            self.status.configure(text=f"FM Router обновлён до версии {fi.VERSION}.", text_color=ACCENT)
            self.after(2500, self.destroy)

    def fail(self, e: Exception) -> None:
        self.status.configure(text=f"Не удалось установить: {e}", text_color="#ff8a8a")
        self.btn.configure(state="normal", text="Повторить", command=self.start)


if __name__ == "__main__":
    # не держим папку программы «текущей» — иначе Windows не даст её обновить
    # (старые версии запускали установщик прямо из неё)
    try:
        os.chdir(tempfile.gettempdir())
    except OSError:
        pass
    Setup().mainloop()
