"""Установка и удаление FM Router — как у других программ FM-IT:
папка %LOCALAPPDATA%\\Programs\\FM Router, ярлыки в «Пуске» и на рабочем столе,
запись в «Параметры → Приложения». Права администратора не нужны.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import winreg
from pathlib import Path

APP = "FM Router"
VERSION = "1.5.1"
PUBLISHER = "FM-IT"
EXE = "FM Router.exe"
UNINSTALL_KEY = r"Software\Microsoft\Windows\CurrentVersion\Uninstall\FM Router"
NO_WINDOW = 0x08000000

LOCAL = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
INSTALL_DIR = LOCAL / "Programs" / APP
DATA_DIR = LOCAL / "FM-IT" / "Router"  # история трафика, свои имена устройств, настройки окна
START_MENU = Path(os.environ.get("APPDATA", "")) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "FM-IT"


def desktop_dir() -> Path:
    try:
        import ctypes
        from ctypes import wintypes
        buf = ctypes.create_unicode_buffer(wintypes.MAX_PATH)
        ctypes.windll.shell32.SHGetFolderPathW(None, 0x0010, None, 0, buf)  # CSIDL_DESKTOPDIRECTORY
        if buf.value:
            return Path(buf.value)
    except Exception:  # noqa: BLE001
        pass
    return Path.home() / "Desktop"


def shortcut_paths() -> list[Path]:
    return [START_MENU / f"{APP}.lnk", desktop_dir() / f"{APP}.lnk"]


def make_shortcut(lnk: Path, target: Path, icon: Path | None = None) -> None:
    lnk.parent.mkdir(parents=True, exist_ok=True)
    q = lambda s: str(s).replace("'", "''")  # noqa: E731 — кавычки для PowerShell
    ps = (f"$s=(New-Object -ComObject WScript.Shell).CreateShortcut('{q(lnk)}');"
          f"$s.TargetPath='{q(target)}';$s.WorkingDirectory='{q(target.parent)}';"
          f"$s.IconLocation='{q(icon or target)},0';$s.Description='{APP} — управление роутером';$s.Save()")
    subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", ps],
                   creationflags=NO_WINDOW, check=True, capture_output=True, timeout=30)


def is_running() -> bool:
    r = subprocess.run(["tasklist", "/FI", f"IMAGENAME eq {EXE}", "/NH"], capture_output=True,
                       creationflags=NO_WINDOW, text=True, errors="replace")
    return EXE.lower() in r.stdout.lower()


def close_running() -> None:
    subprocess.run(["taskkill", "/IM", EXE, "/F"], capture_output=True, creationflags=NO_WINDOW)


def dir_size_kb(path: Path) -> int:
    return sum(f.stat().st_size for f in path.rglob("*") if f.is_file()) // 1024


def register(install_dir: Path) -> None:
    exe = install_dir / EXE
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, UNINSTALL_KEY) as k:
        for name, value in (("DisplayName", APP), ("DisplayVersion", VERSION), ("Publisher", PUBLISHER),
                            ("DisplayIcon", f'"{exe}",0'), ("InstallLocation", str(install_dir)),
                            ("UninstallString", f'"{exe}" --uninstall'),
                            ("QuietUninstallString", f'"{exe}" --uninstall --quiet')):
            winreg.SetValueEx(k, name, 0, winreg.REG_SZ, value)
        winreg.SetValueEx(k, "NoModify", 0, winreg.REG_DWORD, 1)
        winreg.SetValueEx(k, "NoRepair", 0, winreg.REG_DWORD, 1)
        winreg.SetValueEx(k, "EstimatedSize", 0, winreg.REG_DWORD, dir_size_kb(install_dir))


def unregister() -> None:
    try:
        winreg.DeleteKey(winreg.HKEY_CURRENT_USER, UNINSTALL_KEY)
    except OSError:
        pass


# ---------- удаление (вызывается как «FM Router.exe --uninstall») ----------
def _msg(text: str, flags: int) -> int:
    import ctypes
    return ctypes.windll.user32.MessageBoxW(None, text, f"Удаление {APP}", flags | 0x40000)  # поверх окон


def uninstall(quiet: bool = False) -> None:
    import sys
    here = Path(sys.executable).resolve().parent
    if not quiet and _msg(f"Удалить {APP} с этого компьютера?", 0x4 | 0x20) != 6:  # Да/Нет, вопрос
        return
    drop_data = (not quiet) and _msg(
        "Удалить также историю трафика, свои имена устройств и список доверенных?\n\n"
        "«Нет» — оставить: пригодится, если установите программу снова.", 0x4 | 0x20 | 0x100) == 6

    for lnk in shortcut_paths():
        lnk.unlink(missing_ok=True)
    try:
        START_MENU.rmdir()  # только если в папке FM-IT больше ничего нет
    except OSError:
        pass
    unregister()
    try:  # сохранённый пароль администратора роутера — из диспетчера учётных данных Windows
        import keyring
        for key in ("user@192.168.1.1", "pwd@192.168.1.1"):
            try:
                keyring.delete_password(APP, key)
            except Exception:  # noqa: BLE001
                pass
    except ImportError:
        pass
    if drop_data:
        shutil.rmtree(DATA_DIR, ignore_errors=True)
    # Запущенный файл не может удалить сам себя — папку удалит cmd через пару секунд
    if here.name == APP and here.parent.name == "Programs":
        subprocess.Popen(f'cmd /c ping -n 3 127.0.0.1 >nul & rmdir /s /q "{here}"',
                         creationflags=NO_WINDOW | 0x00000008, close_fds=True)  # DETACHED_PROCESS
    if not quiet:
        _msg(f"{APP} удалён.", 0x40)
