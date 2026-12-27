"""Masaüstüne konsolsuz çalışan 'EdgeNotes' kısayolu oluşturur (yalnızca Windows)."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path


def create() -> str:
    """Hata metni döner ("" = başarılı)."""
    if sys.platform != "win32":
        return "Windows"
    here = Path(__file__).resolve().parent
    exe = Path(sys.executable)
    pyw = exe.with_name("pythonw.exe")

    def q(s) -> str:  # PowerShell tek tırnak kaçışı
        return str(s).replace("'", "''")

    ps = (
        "$ErrorActionPreference='Stop';"
        "$d=[Environment]::GetFolderPath('Desktop');"
        "$s=(New-Object -ComObject WScript.Shell).CreateShortcut((Join-Path $d 'EdgeNotes.lnk'));"
        f"$s.TargetPath='{q(pyw if pyw.exists() else exe)}';"
        f"$s.Arguments='\"{q(here / 'main.py')}\"';"
        f"$s.WorkingDirectory='{q(here)}';"
        f"$s.IconLocation='{q(here / 'edgenotes.ico')}';"
        "$s.Description='EdgeNotes';$s.Save()"
    )
    try:
        subprocess.run(["powershell", "-NoProfile", "-Command", ps], check=True, timeout=60,
                       stdin=subprocess.DEVNULL, capture_output=True,
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        return ""
    except (OSError, subprocess.SubprocessError) as e:
        return str(e)
