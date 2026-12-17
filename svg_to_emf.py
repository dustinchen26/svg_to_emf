import os
import shutil
import subprocess
import sys
from pathlib import Path

# 若想改用商業 SDK 路線（不依賴 Inkscape），可將 USE_ASPOSE_FALLBACK 設為 True
# （需先安裝: pip install aspose-imaging，且免安裝版可能帶浮水印）
USE_ASPOSE_FALLBACK = False
REQUIRED_PIP_PACKAGES: list[str] = []


def ensure_pip_packages(packages: list[str]) -> None:
    for pkg in packages:
        mod_name = pkg.split("[")[0].replace("-", "_")
        try:
            __import__(mod_name)
        except ImportError:
            print(f"正在安裝 Python 套件: {pkg} ...")
            subprocess.run(
                [sys.executable, "-m", "pip", "install", pkg],
                check=False,
            )


def find_inkscape() -> str | None:
    in_path = shutil.which("inkscape") or shutil.which("inkscape.exe")
    if in_path:
        return in_path

    candidates = [
        r"C:\Program Files\Inkscape\bin\inkscape.exe",
        r"C:\Program Files\Inkscape\inkscape.exe",
        r"C:\Program Files (x86)\Inkscape\bin\inkscape.exe",
        r"C:\Program Files (x86)\Inkscape\inkscape.exe",
    ]
    for path in candidates:
        if os.path.exists(path):
            return path
    return None


def install_inkscape_via_winget() -> str | None:
    winget_exe = shutil.which("winget") or shutil.which("winget.exe")
    if not winget_exe:
        print("找不到 winget，請手動安裝 Inkscape 後再執行一次。")
        return None

    print("本機尚未安裝 Inkscape，正在透過 winget 自動安裝（Inkscape.Inkscape）...")
    cmd = [
        winget_exe,
        "install",
        "-e",
        "--id",
        "Inkscape.Inkscape",
        "--accept-source-agreements",
        "--accept-package-agreements",
    ]
    res = subprocess.run(cmd)
    if res.returncode != 0:
        print("Inkscape 自動安裝未完成，請確認網路或系統權限。")
        return None

    return find_inkscape()


def convert_svg_to_emf_inkscape(inkscape_exe: str, svg_path: Path, emf_path: Path) -> bool:
    cmd = [
        inkscape_exe,
        str(svg_path.resolve()),
        "--export-type=emf",
        f"--export-filename={str(emf_path.resolve())}",
    ]
    try:
        result = subprocess.run(
            cmd,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=60,
        )
        return result.returncode == 0 and emf_path.exists() and emf_path.stat().st_size > 0
    except Exception:
        return False


def convert_svg_to_emf_aspose(svg_path: Path, emf_path: Path) -> bool:
    try:
        import aspose.imaging as im
        from aspose.imaging.imageoptions import EmfOptions

        with im.Image.load(str(svg_path.resolve())) as image:
            image.save(str(emf_path.resolve()), EmfOptions())
        return emf_path.exists() and emf_path.stat().st_size > 0
    except Exception:
        return False


def main() -> None:
    ensure_pip_packages(REQUIRED_PIP_PACKAGES)

    cwd = Path(".")
    svg_files = sorted(cwd.glob("*.svg"))
    if not svg_files:
        print("當前目錄找不到任何 .svg 檔案。")
        return

    inkscape_exe = find_inkscape()
    if not inkscape_exe and not USE_ASPOSE_FALLBACK:
        inkscape_exe = install_inkscape_via_winget()

    if not inkscape_exe and not USE_ASPOSE_FALLBACK:
        print("無法取得可用的 Inkscape，已中止轉換。")
        return

    print(f"找到 {len(svg_files)} 個 SVG 檔案，開始轉成 EMF...\n")
    success = 0

    for svg in svg_files:
        emf = svg.with_suffix(".emf")
        print(f"轉換中: {svg.name} -> {emf.name} ... ", end="", flush=True)

        ok = False
        if inkscape_exe:
            ok = convert_svg_to_emf_inkscape(inkscape_exe, svg, emf)
        elif USE_ASPOSE_FALLBACK:
            ok = convert_svg_to_emf_aspose(svg, emf)

        if ok:
            print("成功")
            success += 1
        else:
            print("失敗")

    print(f"\n完成！成功轉換 {success}/{len(svg_files)} 個檔案。")


if __name__ == "__main__":
    main()