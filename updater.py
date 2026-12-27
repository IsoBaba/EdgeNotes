"""Otomatik güncelleme: GitHub'da yayımlanan son sürümü (Release) indirir.

Akış (git gerektirmez, hesap gerektirmez):
1. Arka planda son sürüm numarası sorulur; yeniyse kaynak zip'i indirilip ayrı bir klasöre açılır.
2. Yeni sürüm `main.py --selftest` ile denenir; açılmazsa atılır.
3. Dosyalar çalışan programın üzerine YAZILMAZ; bir sonraki açılışta (veya "Yeniden başlat ve
   güncelle" ile) apply_pending() eskisini yedekleyip yenisini yerleştirir.
4. Yeni sürüm iki açılışta da ayakta kalamazsa yedek geri konur ve o sürüm atlanır.

Kurulum dosyasıyla kurulmuşsa (frozen) kaynak zip'i yerine sürümdeki EdgeNotes-Setup.exe indirilir,
SHA-256 özeti denetlenir ve bir sonraki açılışta sessizce çalıştırılır; iki kez başarısız olursa o
sürüm atlanır.

Program bir git klasöründen çalışıyorsa (geliştirme) dosyalara hiç dokunulmaz; yalnızca yeni bir
commit oluştuğunda yeniden başlatma önerilir.
"""
from __future__ import annotations

import hashlib
import importlib.metadata
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

from PySide6.QtCore import QObject, QTimer, Signal

import config
import frozen
from i18n import tr
from version import REPO, __version__

APP_DIR = Path(__file__).resolve().parent
STARTUP_DELAY_MS = 3 * 60 * 1000  # açılıştan 3 dk sonra: ağ bağlantısı oturmuş olur
MAX_ZIP = 50_000_000
MAX_SETUP = 200_000_000
SETUP_NAME = "EdgeNotes-Setup.exe"


def _work() -> Path:
    return config.config_dir() / "update"


def parse_version(tag: str) -> tuple[int, ...] | None:
    m = re.fullmatch(r"v?(\d+)\.(\d+)\.(\d+)", tag.strip())
    return tuple(int(x) for x in m.groups()) if m else None


def is_dev() -> bool:
    return (APP_DIR / ".git").exists()


def git_head() -> str:
    """Geçerli commit (git komutu çalıştırmadan)."""
    try:
        g = APP_DIR / ".git"
        head = (g / "HEAD").read_text("utf-8").strip()
        if not head.startswith("ref: "):
            return head
        ref = head[5:]
        if (g / ref).exists():
            return (g / ref).read_text("utf-8").strip()
        for ln in (g / "packed-refs").read_text("utf-8").splitlines():
            if ln.endswith(" " + ref):
                return ln.split()[0]
    except OSError:
        pass
    return ""


def _state() -> dict:
    try:
        return json.loads((_work() / "state.json").read_text("utf-8"))
    except (OSError, ValueError):
        return {}


def _save_state(st: dict) -> None:
    _work().mkdir(parents=True, exist_ok=True)
    (_work() / "state.json").write_text(json.dumps(st), "utf-8")


def _get(url: str, limit: int) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "EdgeNotes"})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = r.read(limit + 1)
    if len(data) > limit:
        raise ValueError("beklenenden büyük dosya")
    return data


def _setup_asset(release: dict) -> tuple[str, str] | None:
    """Sürümdeki kurulum dosyası: (adres, sha256). Dosya veya özeti yoksa None."""
    for a in release.get("assets", []):
        algo, _, digest = (a.get("digest") or "").partition(":")
        if a.get("name") == SETUP_NAME and algo == "sha256" and re.fullmatch(r"[0-9a-f]{64}", digest):
            return a["browser_download_url"], digest
    return None


def _release() -> dict:
    return json.loads(_get(f"https://api.github.com/repos/{REPO}/releases/latest", 5_000_000))


def latest_release() -> str:
    """Kurulabilecek son sürümün etiketi; henüz yoksa ""."""
    try:
        rel = _release()
        tag = rel["tag_name"]
        if frozen.FROZEN and _setup_asset(rel) is None:
            return ""  # sürüm yayımlandı ama kurulum dosyası henüz yüklenmedi
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return ""
        raise
    if parse_version(tag) is None:
        raise ValueError(f"geçersiz sürüm etiketi: {tag!r}")
    return tag


def requirements_ok(req_file: Path) -> bool:
    """Gereken paketler kurulu mu? (çalışan PySide6 kendi üzerine güncellenemez)"""
    for ln in req_file.read_text("utf-8").splitlines():
        ln = ln.split("#")[0].strip()
        if not ln:
            continue
        m = re.fullmatch(r"([A-Za-z0-9_.-]+)\s*(?:>=\s*([\d.]+))?", ln)
        if not m:
            return False
        try:
            have = importlib.metadata.version(m[1])
        except importlib.metadata.PackageNotFoundError:
            return False
        nums = lambda v: [int(x) for x in re.findall(r"\d+", v)[:3]]
        if m[2] and nums(have) < nums(m[2]):
            return False
    return True


def _stage_setup(tag: str) -> str:
    rel = _release()
    asset = _setup_asset(rel)
    if rel.get("tag_name") != tag or asset is None:
        raise ValueError("sürüm bu sırada değişti")
    data = _get(asset[0], MAX_SETUP)
    if hashlib.sha256(data).hexdigest() != asset[1]:
        raise ValueError("indirilen dosya bozuk (SHA-256 uyuşmuyor)")
    staged = _work() / "staged"
    shutil.rmtree(staged, ignore_errors=True)
    staged.mkdir(parents=True)
    (staged / SETUP_NAME).write_bytes(data)
    st = _state()
    st["staged"] = tag
    _save_state(st)
    return "ready"


def _apply_setup() -> bool:
    """Kurulum dosyasını sessizce başlat. True: program hemen kapanmalı."""
    st = _state()
    current = parse_version(__version__) or ()
    trial = st.get("trial")
    if trial and (parse_version(trial) or ()) <= current:  # önceki kurulum başarılı oldu
        st.pop("trial")
        st.pop("attempts", None)
        _save_state(st)
    tag = st.pop("staged", None)
    if not tag:
        return False
    setup = _work() / "staged" / SETUP_NAME
    if (parse_version(tag) or ()) <= current or not setup.exists():
        _save_state(st)
        shutil.rmtree(setup.parent, ignore_errors=True)
        return False
    st["attempts"] = st.get("attempts", 0) + 1 if st.get("trial") == tag else 1
    st["trial"] = tag
    if st["attempts"] >= 2:
        st["skip"] = tag  # bu deneme de olmazsa bir daha indirilmesin
    _save_state(st)
    try:
        frozen.spawn([str(setup), "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/RELAUNCH=1",
                      f"/DIR={frozen.EXE.parent}"], setup.parent)
    except OSError as e:
        print(f"[güncelleme] kurulum başlatılamadı: {e}", flush=True)
        return False
    print(f"[güncelleme] {tag} kuruluyor", flush=True)
    return True


def stage(tag: str) -> str:
    """Sürümü indir, dene, kurulmaya hazırla. Dönen: "ready" / "failed" / "manual"."""
    if frozen.FROZEN:
        return _stage_setup(tag)
    work = _work()
    tmp = work / "tmp"
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir(parents=True)
    try:
        z = tmp / "src.zip"
        z.write_bytes(_get(f"https://github.com/{REPO}/archive/refs/tags/{tag}.zip", MAX_ZIP))
        with zipfile.ZipFile(z) as f:
            f.extractall(tmp / "src")
        roots = [p for p in (tmp / "src").iterdir() if p.is_dir()]
        if len(roots) != 1 or not (roots[0] / "main.py").exists():
            return "failed"
        new = roots[0]
        if not requirements_ok(new / "requirements.txt"):
            return "manual"
        env = dict(os.environ, EDGENOTES_CONFIG_DIR=str(tmp / "cfg"), PYTHONDONTWRITEBYTECODE="1")
        r = subprocess.run([sys.executable, str(new / "main.py"), "--selftest"], cwd=new, env=env,
                           timeout=90, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                           stderr=subprocess.DEVNULL,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        if r.returncode != 0:
            return "failed"
        shutil.rmtree(work / "staged", ignore_errors=True)
        shutil.move(str(new), str(work / "staged"))
        st = _state()
        st["staged"] = tag  # klasör tamamlandıktan sonra yazılır: yarım kalan kurulmaz
        _save_state(st)
        return "ready"
    except subprocess.TimeoutExpired:
        return "failed"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def discard_pending() -> None:
    st = _state()
    if st.pop("staged", None):
        _save_state(st)
    shutil.rmtree(_work() / "staged", ignore_errors=True)


def _copy_over(src: Path, dst: Path) -> None:
    shutil.copytree(src, dst, dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__", ".git"))


def _restore() -> bool:
    try:
        _copy_over(_work() / "backup", APP_DIR)
        return True
    except OSError as e:
        print(f"[güncelleme] yedek geri yüklenemedi: {e}", flush=True)
        return False


def apply_pending() -> bool:
    """Açılışta çağrılır. Dosyalar değiştiyse True döner: program yeniden başlatılmalı."""
    if frozen.FROZEN:
        return _apply_setup()
    if is_dev():
        return False
    st = _state()
    if st.get("trial"):  # önceki güncelleme henüz "sağlam" diye işaretlenmedi
        st["attempts"] = st.get("attempts", 0) + 1
        if st["attempts"] > 2:
            bad = st.pop("trial")
            st.pop("attempts")
            st["skip"] = bad
            _save_state(st)
            print(f"[güncelleme] {bad} açılamadı, önceki sürüme dönülüyor", flush=True)
            return _restore()
        _save_state(st)
        return False
    tag = st.pop("staged", None)
    if not tag:
        return False
    _save_state(st)
    staged, backup = _work() / "staged", _work() / "backup"
    if (parse_version(tag) or ()) <= (parse_version(__version__) or ()):  # elle güncellenmiş
        shutil.rmtree(staged, ignore_errors=True)
        return False
    try:
        shutil.rmtree(backup, ignore_errors=True)
        _copy_over(APP_DIR, backup)
    except OSError as e:
        print(f"[güncelleme] yedek alınamadı, kurulmadı: {e}", flush=True)
        return False
    try:
        _copy_over(staged, APP_DIR)
    except OSError as e:
        print(f"[güncelleme] kurulamadı, geri alınıyor: {e}", flush=True)
        _restore()
        return False
    shutil.rmtree(staged, ignore_errors=True)
    st["trial"], st["attempts"] = tag, 0
    _save_state(st)
    print(f"[güncelleme] {tag} kuruldu", flush=True)
    return True


def confirm_ok() -> None:
    """Program sorunsuz açıldı: güncellemeyi kalıcı say."""
    if frozen.FROZEN:  # başarı, sürüm numarasından anlaşılır (_apply_setup)
        return
    st = _state()
    if st.pop("trial", None):
        st.pop("attempts", None)
        _save_state(st)


class Updater(QObject):
    changed = Signal()        # durum metni değişti
    ready = Signal(str)       # yeniden başlatılabilir (sürüm veya "")
    _done = Signal(str, str)  # iş parçacığından: (durum, ayrıntı)

    def __init__(self, enabled: bool, parent=None):
        super().__init__(parent)
        self.enabled = enabled
        self.is_ready = False
        self.status = tr("Henüz denetlenmedi.")
        self._busy = False
        self._done.connect(self._finished)
        if is_dev():
            self._head = git_head()
            t = QTimer(self)
            t.setInterval(30_000)
            t.timeout.connect(self._watch_head)
            t.start()
        QTimer.singleShot(STARTUP_DELAY_MS, lambda: self.check() if self.enabled else None)
        QTimer.singleShot(20_000, confirm_ok)

    def set_enabled(self, on: bool):
        self.enabled = on
        if not on and not self._busy:
            discard_pending()

    def _set(self, status: str):
        self.status = status
        self.changed.emit()

    def _watch_head(self):
        if self.enabled and not self.is_ready and git_head() != self._head:
            self.is_ready = True
            self._set(tr("Program dosyaları değişti. Yeniden başlatınca devreye girer."))
            self.ready.emit("")

    def check(self):
        if self._busy or self.is_ready:
            return
        self._busy = True
        self._set(tr("Denetleniyor…"))
        threading.Thread(target=self._run, daemon=True).start()

    def _run(self):
        try:
            tag = latest_release()
            if is_dev():
                self._done.emit("dev", tag or "–")
            elif not tag or parse_version(tag) <= parse_version(__version__) or _state().get("skip") == tag:
                self._done.emit("current", "")
            elif _state().get("staged") == tag:
                self._done.emit("ready", tag)
            else:
                self._done.emit("downloading", tag)
                self._done.emit(stage(tag), tag)
        except Exception as e:  # ağ yok, GitHub yanıt vermiyor vb.
            self._done.emit("error", str(e))

    def _finished(self, kind: str, detail: str):
        print(f"[güncelleme] {kind} {detail}", flush=True)
        if kind == "downloading":
            self._set(tr("Yeni sürüm indiriliyor: {}", detail))
            return
        self._busy = False
        if kind == "ready":
            self.is_ready = True
        self._set({
            "dev": tr("Geliştirme klasörü: dosyalara dokunulmaz. Yayımlanan son sürüm: {}", detail),
            "current": tr("EdgeNotes güncel."),
            "ready": tr("Yeni sürüm hazır: {}. Yeniden başlatınca kurulur.", detail),
            "failed": tr("Sürüm {} açılış denemesini geçemedi; kurulmadı.", detail),
            "manual": tr("Sürüm {} ek kurulum gerektiriyor. Sürüm sayfasından elle kurulmalı.", detail),
        }.get(kind) or tr("Denetlenemedi: {}", detail))
        if kind == "ready":
            self.ready.emit(detail)
