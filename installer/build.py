"""EdgeNotes-Setup.exe üretir (Windows).

    pip install pyinstaller PySide6      +  Inno Setup 6
    python installer/build.py [--iscc YOL] [--out KLASÖR]
"""
import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from version import __version__  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--iscc", default=r"C:\Program Files (x86)\Inno Setup 6\ISCC.exe")
ap.add_argument("--out", default=str(ROOT / "dist"))
a = ap.parse_args()
out = Path(a.out).resolve()
out.mkdir(parents=True, exist_ok=True)

nums = ", ".join(__version__.split(".") + ["0"])
(out / "version_info.txt").write_text(f"""VSVersionInfo(ffi=FixedFileInfo(filevers=({nums}), prodvers=({nums})), kids=[
 StringFileInfo([StringTable('040904B0', [StringStruct('CompanyName','IsoBaba'), StringStruct('FileDescription','EdgeNotes'),
  StringStruct('FileVersion','{__version__}'), StringStruct('ProductName','EdgeNotes'), StringStruct('ProductVersion','{__version__}'),
  StringStruct('LegalCopyright','MIT License'), StringStruct('OriginalFilename','EdgeNotes.exe')])]),
 VarFileInfo([VarStruct('Translation',[1033,1200])])])""", "utf-8")

subprocess.run([sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--windowed", "--onedir", "--log-level=WARN",
                "--name=EdgeNotes", f"--icon={ROOT / 'edgenotes.ico'}", f"--add-data={ROOT / 'edgenotes.ico'}{os.pathsep}.",
                f"--version-file={out / 'version_info.txt'}", f"--distpath={out}", f"--workpath={out / 'work'}",
                f"--specpath={out}", str(ROOT / "main.py")], check=True)

app = out / "EdgeNotes"
qt = app / "_internal" / "PySide6"
# kullanılmayan büyük parçalar
for name in ("opengl32sw.dll", "Qt6Pdf.dll", "Qt6Qml.dll", "Qt6QmlModels.dll", "Qt6QmlMeta.dll", "Qt6QmlWorkerScript.dll",
             "Qt6Quick.dll", "Qt6VirtualKeyboard.dll", "Qt6OpenGL.dll", "plugins/imageformats/qpdf.dll",
             "plugins/platforminputcontexts/qtvirtualkeyboardplugin.dll"):
    (qt / name).unlink(missing_ok=True)
for qm in (qt / "translations").glob("*.qm"):
    if qm.name != "qtbase_tr.qm":
        qm.unlink()
lic = app / "licenses"
lic.mkdir()
shutil.copy(ROOT / "LICENSE", lic / "EdgeNotes-MIT.txt")
for f in ("LGPL-3.0.txt", "GPL-3.0.txt", "THIRD-PARTY.txt"):
    shutil.copy(ROOT / "installer" / f, lic / f)
shutil.copy(Path(sys.base_prefix) / "LICENSE.txt", lic / "Python.txt")

test = dict(os.environ, EDGENOTES_CONFIG_DIR=str(out / "selftest"))
r = subprocess.run([str(app / "EdgeNotes.exe"), "--selftest"], env=test, timeout=60)
if r.returncode:
    sys.exit("selftest başarısız: " + str(out / "selftest" / "edgenotes.log"))
subprocess.run([a.iscc, "/Qp", f"/DVersion={__version__}", f"/DSrc={app}", f"/DOut={out}",
                str(ROOT / "installer" / "EdgeNotes.iss")], check=True)
print("hazır:", out / "EdgeNotes-Setup.exe", (out / "EdgeNotes-Setup.exe").stat().st_size // 1_000_000, "MB")
