"""Ferrero - spelling trainer desktop app (pywebview + SQLite). Fully offline: no network access.

Data lives in %APPDATA%/Ferrero/spelling.db:
  words    - every word (IELTS bank + the user's own) with its practice history
  meta     - settings (excel path, theme, voice, session size)
  pending  - answers of an unfinished session (applied on next start if the app was closed)
The user's Excel file is only read (sheet MyWords, column A); the DB keeps a copy as backup.
"""
import json, os, re, shutil, sqlite3, sys
import subprocess  # nosec B404 - only used by the installer step
from datetime import date

import webview

APP = "Ferrero"
OLD_APP = "SpellingTrainer"   # earlier name: data is migrated once
BASE = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
UI = os.path.join(BASE, "ui")
DATA = os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")), APP)
OLD_DB = os.path.join(os.path.dirname(DATA), OLD_APP, "spelling.db")
os.makedirs(DATA, exist_ok=True)
DB = os.path.join(DATA, "spelling.db")
if not os.path.exists(DB) and os.path.exists(OLD_DB):
    shutil.copy2(OLD_DB, DB)
DICT = os.path.join(BASE, "dict.db")
WORD_RE = re.compile(r"^[A-Za-z][A-Za-z' -]*$")


def db():
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    return c


def init_db():
    with db() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS words(key TEXT PRIMARY KEY, word TEXT, src TEXT, correct INT DEFAULT 0, wrong INT DEFAULT 0,
            streak INT DEFAULT 0, bookmark INT DEFAULT 0, bm_correct INT DEFAULT 0, last TEXT DEFAULT '', in_excel INT DEFAULT 0);
        CREATE TABLE IF NOT EXISTS meta(k TEXT PRIMARY KEY, v TEXT);
        CREATE TABLE IF NOT EXISTS pending(id INT PRIMARY KEY, json TEXT);
        """)
        bank = load_bank()
        c.executemany("INSERT OR IGNORE INTO words(key,word,src) VALUES(?,?,'ielts')", [(w.lower(), w) for w in bank])


def load_bank():
    return open(os.path.join(UI, "ielts_words.js"), encoding="utf8").read().split("`")[1].split()


def get_meta(k, default=None):
    with db() as c:
        r = c.execute("SELECT v FROM meta WHERE k=?", (k,)).fetchone()
    return r["v"] if r else default


def set_meta(k, v):
    with db() as c:
        c.execute("INSERT OR REPLACE INTO meta VALUES(?,?)", (k, str(v)))


def read_excel(path):
    import openpyxl
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    ws = wb["MyWords"] if "MyWords" in wb.sheetnames else wb.worksheets[0]
    out, seen = [], set()
    for row in ws.iter_rows(min_col=1, max_col=1, values_only=True):
        w = str(row[0] or "").strip()
        if w and WORD_RE.match(w) and w.lower() != "word" and w.lower() not in seen:
            seen.add(w.lower()); out.append(w)
    wb.close()
    return out


def sync_excel():
    """Read the user's words from Excel into the DB. Returns a status string."""
    path = get_meta("excel_path")
    if not path:
        return "none"
    if not os.path.exists(path):
        return "missing"          # keep using the backup copy in the DB
    try:
        words = read_excel(path)
    except Exception:
        return "unreadable"
    with db() as c:
        c.execute("UPDATE words SET in_excel=0")
        for w in words:
            c.execute("INSERT INTO words(key,word,src,in_excel) VALUES(?,?,'mine',1) "
                      "ON CONFLICT(key) DO UPDATE SET src='mine', in_excel=1", (w.lower(), w))
    return "ok"


def apply_results(results):
    """results: list of {key, ok}. Applied in order (one session)."""
    today = date.today().isoformat()
    with db() as c:
        for r in results:
            row = c.execute("SELECT * FROM words WHERE key=?", (r["key"],)).fetchone()
            if not row:
                continue
            if r["ok"]:
                c.execute("UPDATE words SET correct=correct+1, streak=streak+1, bm_correct=bm_correct+bookmark, last=? WHERE key=?", (today, r["key"]))
            else:
                c.execute("UPDATE words SET wrong=wrong+1, streak=0, bm_correct=0, last=? WHERE key=?", (today, r["key"]))
        c.execute("DELETE FROM pending")


class Api:
    _window = None

    def state(self):
        status = sync_excel()
        with db() as c:
            rows = [dict(r) for r in c.execute("SELECT * FROM words")]
        mine = [r for r in rows if r["src"] == "mine"]
        # if the Excel file is gone, every word ever imported stays available from the DB
        if status == "ok":
            mine = [r for r in mine if r["in_excel"]]
        return {
            "words": rows, "mine": [r["key"] for r in mine], "bank": [w.lower() for w in load_bank()],
            "excel": os.path.basename(get_meta("excel_path", "") or ""), "excelStatus": status,
            "settings": {k: get_meta(k) for k in ("theme", "voice", "count", "gender")},
        }

    def choose_excel(self):
        res = self._window.create_file_dialog(webview.OPEN_DIALOG, file_types=("Excel files (*.xlsx)",))
        if not res:
            return None
        path = res[0] if isinstance(res, (list, tuple)) else res
        try:
            read_excel(path)
        except Exception as e:
            return {"error": f"Could not read this file: {e}"}
        set_meta("excel_path", path)
        return self.state()

    def save_pending(self, results):
        with db() as c:
            c.execute("INSERT OR REPLACE INTO pending VALUES(1,?)", (json.dumps(results),))

    def commit(self, results):
        apply_results(results)
        return self.state()

    def bookmark(self, key, on):
        with db() as c:
            c.execute("UPDATE words SET bookmark=? WHERE key=?", (1 if on else 0, key))

    def set_setting(self, k, v):
        set_meta(k, v)

    def define(self, word):
        """Offline lookup in the bundled WordNet/CMUdict database."""
        w = word.lower().strip()
        forms = [w] + [w[:-n] + e for n, e in ((1, ""), (2, ""), (3, ""), (3, "y"), (3, "e"), (2, "e")) if len(w) > n + 2]
        c = sqlite3.connect(f"file:{DICT}?mode=ro", uri=True)
        try:
            own = c.execute("SELECT ipa FROM d WHERE key=?", (w,)).fetchone()
            ipa = own[0] if own else ""
            for f in forms:          # exact word first, then simple base forms (rhythms -> rhythm)
                r = c.execute("SELECT pos, def, ex, ipa FROM d WHERE key=? AND def<>''", (f,)).fetchone()
                if r:
                    return {"pos": r[0], "def": r[1], "ex": r[2], "ipa": ipa or r[3]}
            if ipa:
                return {"pos": "", "def": "", "ex": "", "ipa": ipa}
        finally:
            c.close()
        return None

    def export_excel(self):
        import openpyxl
        res = self._window.create_file_dialog(webview.SAVE_DIALOG, save_filename="spelling-progress.xlsx")
        if not res:
            return False
        path = res[0] if isinstance(res, (list, tuple)) else res
        wb = openpyxl.Workbook(); ws = wb.active; ws.title = "Progress"
        ws.append(["Word", "Source", "Correct", "Wrong", "Streak", "Bookmarked", "Last seen"])
        with db() as c:
            for r in c.execute("SELECT * FROM words WHERE correct+wrong>0 OR bookmark=1 OR src='mine' ORDER BY wrong DESC"):
                ws.append([r["word"], "My word" if r["src"] == "mine" else "IELTS", r["correct"], r["wrong"], r["streak"], "★" if r["bookmark"] else "", r["last"]])
        wb.save(path)
        return True


PROGS = os.path.join(os.environ.get("LOCALAPPDATA", DATA), "Programs")
INSTALL_DIR = os.environ.get("FERRERO_INSTALL_DIR") or os.path.join(PROGS, APP)   # override only used for testing
TARGET = os.path.join(INSTALL_DIR, APP + ".exe")
POWERSHELL = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "WindowsPowerShell", "v1.0", "powershell.exe")


def clean_env(**extra):
    """Environment for starting the installed exe: drop PyInstaller's variables so it unpacks itself fresh."""
    env = {k: v for k, v in os.environ.items() if not k.startswith(("_PYI", "_MEI"))}
    env["PYINSTALLER_RESET_ENVIRONMENT"] = "1"
    env.update(extra)
    return env


class InstallerApi:
    _window = None

    def _progress(self, pct, step):
        self._window.evaluate_js(f"progress({pct:.1f},{json.dumps(step)})")

    def install(self):
        try:
            os.makedirs(INSTALL_DIR, exist_ok=True)
            size = os.path.getsize(sys.executable)
            done, chunk = 0, 1 << 20
            tmp = TARGET + ".new"
            with open(sys.executable, "rb") as src, open(tmp, "wb") as dst:
                while True:
                    buf = src.read(chunk)
                    if not buf:
                        break
                    dst.write(buf)
                    done += len(buf)
                    self._progress(done / size * 80, "Copying files")
            os.replace(tmp, TARGET)
            self._progress(85, "Creating shortcuts")
            # paths are passed through environment variables, never spliced into the script text
            ps = ("$s=New-Object -ComObject WScript.Shell;"
                  "foreach($d in @([Environment]::GetFolderPath('Desktop'),[Environment]::GetFolderPath('Programs'))){"
                  "Remove-Item -LiteralPath (Join-Path $d 'Spelling Trainer.lnk') -ErrorAction SilentlyContinue;"
                  "$l=$s.CreateShortcut((Join-Path $d 'Ferrero.lnk'));$l.TargetPath=$env:FERRERO_EXE;"
                  "$l.WorkingDirectory=$env:FERRERO_DIR;$l.IconLocation=$env:FERRERO_EXE+',0';$l.Save()}")
            if not os.environ.get("FERRERO_INSTALL_DIR"):
                subprocess.run([POWERSHELL, "-NoProfile", "-NonInteractive", "-Command", ps],  # nosec B603 - fixed script
                               env=clean_env(FERRERO_EXE=TARGET, FERRERO_DIR=INSTALL_DIR), creationflags=0x08000000, check=True)
                shutil.rmtree(os.path.join(PROGS, OLD_APP), ignore_errors=True)
                ie4 = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "ie4uinit.exe")
                if os.path.exists(ie4):   # refresh Windows' icon cache so the new icon shows at once
                    subprocess.run([ie4, "-show"], creationflags=0x08000000)  # nosec B603 - fixed system tool
            self._progress(100, "Done")
            self._window.evaluate_js("done()")
        except Exception as e:
            log_error(e)
            self._window.evaluate_js(f"failed({json.dumps(str(e))})")

    def finish(self, launch):
        if launch:
            subprocess.Popen([TARGET], cwd=INSTALL_DIR, env=clean_env())  # nosec B603 - our own installed exe
        self._window.destroy()

    def close(self):
        self._window.destroy()


def needs_install():
    return getattr(sys, "frozen", False) and os.path.normcase(sys.executable) != os.path.normcase(TARGET)


def log_error(e):
    import traceback
    with open(os.path.join(DATA, "error.log"), "a", encoding="utf8") as f:
        f.write(f"{date.today()} {''.join(traceback.format_exception(e))}\n")


def run_installer():
    api = InstallerApi()
    api._window = webview.create_window("Install Ferrero", os.path.join(UI, "installer.html"), js_api=api,
                                       width=460, height=520, resizable=False, frameless=True, easy_drag=False)
    webview.start(icon=ICON)


def run_app():
    init_db()
    with db() as c:   # finish a session that was interrupted by closing the app
        p = c.execute("SELECT json FROM pending WHERE id=1").fetchone()
    if p:
        apply_results(json.loads(p["json"]))
    api = Api()
    api._window = webview.create_window("Ferrero", os.path.join(UI, "index.html"), js_api=api,
                                       width=980, height=780, min_size=(560, 640))
    webview.start(private_mode=False, storage_path=os.path.join(DATA, "web"), icon=ICON)


ICON = os.path.join(UI, "icon.ico")   # Windows needs .ico here


def main():
    try:
        run_installer() if needs_install() or "--installer" in sys.argv else run_app()
    except Exception as e:
        log_error(e)
        raise


if __name__ == "__main__":
    main()
