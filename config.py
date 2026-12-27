"""Makineye özel ayarlar. Bu dosya SENKRONİZE EDİLMEZ (her bilgisayarın kendi ayarı olur)."""
import json
import os
import sys
from pathlib import Path


def config_dir() -> Path:
    override = os.environ.get("EDGENOTES_CONFIG_DIR")  # testler ve güncelleme denemesi için
    if override:
        Path(override).mkdir(parents=True, exist_ok=True)
        return Path(override)
    if sys.platform == "win32":
        base = Path(os.environ.get("APPDATA", Path.home()))
    else:
        base = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
    d = base / "EdgeNotes"
    d.mkdir(parents=True, exist_ok=True)
    return d


DEFAULTS = {
    "notes_dir": "",     # boşsa ilk açılış penceresi sorar
    "language": "",      # "tr", "en"; boş = işletim sisteminin dili
    "glass": True,       # cam efekti (Windows'ta çalışır, kapatılabilir)
    "edge": "right",     # "right" veya "left"
    "hide_when_covered": True,  # bir pencere kenarı kaplayınca şeridi gizle
    "pinned": False,     # True: kenardaki notlar sürekli açık (iğnelenmiş)
    "hotkey": "ctrl+alt+n",  # genel kısayol: yeni not (Windows). Boş bırakırsan kapalı olur
    "purge_days": 30,    # silinen notların dosyaları bu kadar gün sonra klasörden kaldırılır (0 = asla)
    "auto_update": True,  # yeni sürümleri GitHub'dan kendiliğinden indir
}


def _path() -> Path:
    return config_dir() / "config.json"


def _read(p: Path) -> str:
    """Notepad bazı sürümlerde ANSI kaydeder (ş, ğ, ı bozulur); birkaç kodlamayı dener."""
    raw = p.read_bytes()
    for enc in ("utf-8-sig", "cp1254", "cp1252"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", "replace")


def load() -> dict:
    cfg = dict(DEFAULTS)
    p = _path()
    if p.exists():
        try:
            cfg.update(json.loads(_read(p)))
        except (OSError, ValueError) as e:
            print(f"UYARI: {p} okunamadı ({e}). Varsayılan ayarlar kullanılıyor.")
    return cfg


def save(cfg: dict) -> None:
    _path().write_text(json.dumps(cfg, indent=2, ensure_ascii=False), "utf-8")
