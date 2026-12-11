"""Сборка установщика: dist\\FM Router Setup.exe.

1) программа -> dist\\FM Router\\ (PyInstaller, папкой — так она быстрее запускается);
2) папка -> payload.zip;
3) setup_gui.py + payload.zip -> один файл «FM Router Setup.exe».
"""
import re
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DIST, BUILD = ROOT / "dist", ROOT / "build"
PI = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--distpath", str(DIST), "--workpath", str(BUILD)]


def run(args):
    print(">", " ".join(map(str, args[3:])))
    subprocess.run(args, cwd=ROOT, check=True)


def version_file() -> Path:
    """Свойства файла FM Router.exe — из fm_install.VERSION, чтобы версия была одна везде."""
    sys.path.insert(0, str(ROOT))
    from fm_install import VERSION
    n = [int(x) for x in VERSION.split(".")] + [0] * 4
    v = ", ".join(map(str, n[:4]))
    text = (ROOT / "version_info.txt").read_text(encoding="utf-8")
    text = re.sub(r"filevers=\([^)]*\), prodvers=\([^)]*\)", f"filevers=({v}), prodvers=({v})", text)
    text = re.sub(r"(Version', ')[\d.]+", rf"\g<1>{VERSION}", text)
    out = BUILD / "version_info.txt"
    BUILD.mkdir(exist_ok=True)
    out.write_text(text, encoding="utf-8")
    return out


def main():
    icon = ROOT / "web" / "img" / "icon.ico"
    run(PI + ["--onedir", "--windowed", "--name", "FM Router", "--icon", str(icon),
              "--version-file", str(version_file()),
              "--add-data", f"{ROOT / 'web'};web",
              "--collect-all", "customtkinter", "--collect-all", "webview", "--collect-all", "netaddr",
              "--hidden-import", "qrcode", "--hidden-import", "app_classic", "--hidden-import", "fm_install",
              str(ROOT / "app.py")])

    payload = BUILD / "payload.zip"
    with zipfile.ZipFile(payload, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        app_dir = DIST / "FM Router"
        for p in sorted(app_dir.rglob("*")):
            if p.is_file():
                z.write(p, Path("FM Router") / p.relative_to(app_dir))
    print(f"payload.zip: {payload.stat().st_size // (1024 * 1024)} МБ")

    run(PI + ["--onefile", "--windowed", "--name", "FM Router Setup", "--icon", str(icon),
              "--add-data", f"{payload};.", "--add-data", f"{icon};.",
              "--add-data", f"{ROOT / 'web' / 'img' / 'icon.png'};.",
              "--collect-all", "customtkinter", str(ROOT / "setup_gui.py")])
    from fm_install import VERSION
    out = DIST / f"FM Router Setup {VERSION}.exe"  # с версией в имени — так его находит обновление
    out.unlink(missing_ok=True)
    (DIST / "FM Router Setup.exe").rename(out)
    print(f"\nГотово: {out} ({out.stat().st_size // (1024 * 1024)} МБ)")


if __name__ == "__main__":
    main()
