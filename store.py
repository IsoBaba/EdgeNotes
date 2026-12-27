"""Not deposu: her not ayrı bir JSON dosyasıdır (<uuid>.json).

Synology Drive ile senkronizasyon için tasarım:
- Her not ayrı dosya -> iki bilgisayar farklı notları düzenlerse çakışma olmaz.
- Aynı not iki yerde düzenlenirse "son değiştirilen kazanır" (modified alanı).
- Silme = dosyayı silmek değil, `deleted: true` işareti (öbür PC notu geri getirmesin).
- Klasör hem QFileSystemWatcher ile hem de periyodik taramayla izlenir
  (Drive dosyaları bazen yeniden adlandırarak yerleştirir, ikisi birlikte sağlam çalışır).
"""
from __future__ import annotations

import json
import os
import shutil
import time
import uuid
from dataclasses import asdict, dataclass, fields
from pathlib import Path

from PySide6.QtCore import QFileSystemWatcher, QObject, QTimer, Signal

import theme


@dataclass
class Note:
    id: str
    text: str = ""
    color: str = "yellow"
    order: float = 0.0
    created: float = 0.0
    modified: float = 0.0
    deleted: bool = False
    archived: bool = False
    remind_at: float = 0.0     # hatırlatma zamanı (epoch saniye), 0 = yok
    remind_done: bool = False  # hatırlatma tetiklendi mi
    title: str = ""            # kullanıcının verdiği başlık (Makale, Sınav...)
    html: str = ""             # biçimli metin (kalın, italik, yazı tipi...)
    deleted_at: float = 0.0    # silinme zamanı; PURGE süresi dolunca dosya da kaldırılır

    @property
    def lines(self) -> list[str]:
        return [ln.strip() for ln in self.text.splitlines() if ln.strip()]

    @property
    def heading(self) -> str:
        """Metnin ilk satırı (başlık verilmediyse görünen ad olarak kullanılır)."""
        ls = self.lines
        return ls[0] if ls else ""

    @property
    def preview_lines(self) -> list[str]:
        return self.lines[1:5]

    @classmethod
    def from_dict(cls, d: dict) -> "Note":
        known = {f.name for f in fields(cls)}
        return cls(**{k: v for k, v in d.items() if k in known})


class NoteStore(QObject):
    changed = Signal()

    def __init__(self, folder: str, purge_days: int = 30, parent=None):
        super().__init__(parent)
        self.dir = Path(folder).expanduser()
        self.dir.mkdir(parents=True, exist_ok=True)
        self.purge_days = purge_days
        self.notes: dict[str, Note] = {}
        self._sig: dict[str, tuple[int, int]] = {}
        self._scan()
        self.purge_deleted()

        self._purge_timer = QTimer(self)
        self._purge_timer.setInterval(6 * 3600 * 1000)  # açık kalırsa 6 saatte bir
        self._purge_timer.timeout.connect(self.purge_deleted)
        self._purge_timer.start()

        self._debounce = QTimer(self)
        self._debounce.setSingleShot(True)
        self._debounce.setInterval(300)
        self._debounce.timeout.connect(self._rescan)

        self._watcher = QFileSystemWatcher([str(self.dir)], self)
        self._watcher.directoryChanged.connect(lambda _p: self._debounce.start())

        self._poll = QTimer(self)
        self._poll.setInterval(4000)
        self._poll.timeout.connect(self._rescan)
        self._poll.start()

    # ---------- disk ----------
    def switch_dir(self, folder: str, copy_existing: bool) -> int:
        """Notlar klasörünü değiştir. copy_existing: eski klasördeki not dosyalarını yenisine kopyala
        (yeni klasörde aynı adlı dosya varsa ona dokunulmaz). Kopyalanan dosya sayısını döner."""
        new = Path(folder).expanduser()
        new.mkdir(parents=True, exist_ok=True)
        copied = 0
        if copy_existing and new.resolve() != self.dir.resolve():
            for p in self.dir.glob("*.json"):
                dst = new / p.name
                if not dst.exists():
                    shutil.copy2(p, dst)
                    copied += 1
        old = self._watcher.directories()
        if old:
            self._watcher.removePaths(old)
        self.dir = new
        self.notes.clear()
        self._sig.clear()
        self._watcher.addPath(str(new))
        self._scan()
        self.purge_deleted()
        self.changed.emit()
        return copied

    def _path(self, nid: str) -> Path:
        return self.dir / f"{nid}.json"

    def _scan(self) -> bool:
        changed = False
        seen: set[str] = set()
        for p in self.dir.glob("*.json"):
            seen.add(p.name)
            try:
                st = p.stat()
                sig = (st.st_mtime_ns, st.st_size)
            except OSError:
                continue
            if self._sig.get(p.name) == sig:
                continue
            try:
                note = Note.from_dict(json.loads(p.read_text("utf-8")))
            except (OSError, ValueError, TypeError, AttributeError):
                continue  # yarım inmiş olabilir; sonraki taramada tekrar denenir
            self._sig[p.name] = sig
            cur = self.notes.get(note.id)
            if cur is None or note.modified > cur.modified:
                self.notes[note.id] = note
                changed = True
        for name in list(self._sig):
            if name not in seen:  # dosya dışarıdan silinmiş
                del self._sig[name]
                if self.notes.pop(name[:-5], None) is not None:
                    changed = True
        return changed

    def _rescan(self) -> None:
        if self._scan():
            self.changed.emit()

    def _write(self, note: Note) -> None:
        path = self._path(note.id)
        tmp = path.with_suffix(".json.tmp")
        data = json.dumps(asdict(note), ensure_ascii=False, indent=2)
        for _ in range(5):  # Drive dosyayı anlık kilitleyebilir
            try:
                tmp.write_text(data, "utf-8")
                os.replace(tmp, path)
                break
            except PermissionError:
                time.sleep(0.05)
        else:
            return
        st = path.stat()
        self._sig[path.name] = (st.st_mtime_ns, st.st_size)  # kendi yazdığımızı tekrar okuma

    # ---------- API ----------
    def active_notes(self) -> list[Note]:
        ns = [n for n in self.notes.values() if not n.deleted and not n.archived]
        return sorted(ns, key=lambda n: (n.order, n.created))

    def new_note(self, color: str | None = None) -> Note:
        now = time.time()
        if color is None:  # her yeni not bir öncekinden farklı renkte açılır
            last = max(self.notes.values(), key=lambda n: n.created, default=None)
            color = theme.next_auto_color(last.color if last else "")
        bottom = max((n.order for n in self.notes.values() if not n.deleted), default=0.0)
        note = Note(id=uuid.uuid4().hex, color=color, order=bottom + 1, created=now, modified=now)
        self.notes[note.id] = note
        self._write(note)
        self.changed.emit()
        return note

    def _touch(self, nid: str, **kw) -> None:
        n = self.notes.get(nid)
        if n is None:
            return
        for k, v in kw.items():
            setattr(n, k, v)
        n.modified = time.time()
        self._write(n)
        self.changed.emit()

    def set_text(self, nid: str, text: str) -> None:
        n = self.notes.get(nid)
        if n is not None and n.text != text:
            self._touch(nid, text=text)

    def set_content(self, nid: str, text: str, html: str) -> None:
        n = self.notes.get(nid)
        if n is not None and (n.text != text or n.html != html):
            self._touch(nid, text=text, html=html)

    def set_title(self, nid: str, title: str) -> None:
        n = self.notes.get(nid)
        if n is not None and n.title != title:
            self._touch(nid, title=title)

    def set_color(self, nid: str, color: str) -> None:
        self._touch(nid, color=color)

    def delete(self, nid: str) -> None:
        self._touch(nid, deleted=True, deleted_at=time.time())

    def reorder(self, ids: list[str]) -> None:
        """Kenar şeridinde sürükleyerek verilen yeni sıra. Yalnızca sırası değişen notlar yazılır."""
        now = time.time()
        for k, nid in enumerate(ids, start=1):
            n = self.notes.get(nid)
            if n is not None and n.order != float(k):
                n.order = float(k)
                n.modified = now
                self._write(n)
        self.changed.emit()

    def purge_deleted(self) -> int:
        """Silineli purge_days günden eski notların dosyalarını klasörden tamamen kaldır."""
        if self.purge_days <= 0:
            return 0
        limit = time.time() - self.purge_days * 86400
        removed = 0
        for n in list(self.notes.values()):
            if not n.deleted or (n.deleted_at or n.modified) > limit:
                continue
            path = self._path(n.id)
            try:
                path.unlink(missing_ok=True)
            except OSError:
                continue  # Drive kilitlemiş olabilir; sonraki turda tekrar denenir
            self._sig.pop(path.name, None)
            del self.notes[n.id]
            removed += 1
        for tmp in self.dir.glob("*.json.tmp"):  # yarım kalmış yazımlardan artakalan
            try:
                if tmp.stat().st_mtime < limit:
                    tmp.unlink()
            except OSError:
                pass
        if removed:
            print(f"[temizlik] {removed} silinmiş not kalıcı olarak kaldırıldı "
                  f"({self.purge_days} günden eski)", flush=True)
        return removed

    # ---------- hatırlatmalar ----------
    def set_reminder(self, nid: str, ts: float) -> None:
        """ts=0 hatırlatmayı kaldırır."""
        self._touch(nid, remind_at=float(ts), remind_done=False)

    def mark_fired(self, nid: str) -> None:
        self._touch(nid, remind_done=True)

    def due_notes(self) -> list[Note]:
        now = time.time()
        return [n for n in self.active_notes()
                if n.remind_at and not n.remind_done and n.remind_at <= now]
