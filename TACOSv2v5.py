# File: TACOSv1v0.py
from __future__ import annotations

import os
import sys
import time
import re
import shutil
import datetime
import subprocess
import platform
import sqlite3
from typing import List, Iterable, Optional, Tuple
from textwrap import shorten

import readchar
import psutil
try:
    from llama_cpp import Llama
except Exception:
    Llama = None  # type: ignore
import PyPDF2


# ==============================
# CONFIG / CONSTANTS
# ==============================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LIBRARY_PATH = os.path.join(BASE_DIR, "library")
NOTES_DIR = os.path.join(BASE_DIR, "notes")
MODEL_PATH = os.path.join(BASE_DIR, "models", "nous-hermes-2-mistral-7b.Q4_K_M.gguf")
DB_PATH = os.path.join(BASE_DIR, "tacos.db")

# Kept for future use
DEFAULT_CENTER_LAT = 49.85
DEFAULT_CENTER_LON = 6.35

TACOS_LOGO = [
    "████████╗  █████╗   ██████╗  ██████╗  ███████╗",
    "╚══██╔══╝ ██╔══██╗ ██╔════╝ ██╔═══██╗ ██╔════╝",
    "   ██║    ███████║ ██║      ██║   ██║ ███████╗",
    "   ██║    ██╔══██║ ██║      ██║   ██║ ╚════██║",
    "   ██║    ██║  ██║ ╚██████╗ ╚██████╔╝ ███████║",
    "   ╚═╝    ╚═╝  ╚═╝  ╚═════╝  ╚═════╝  ╚══════╝",
    "",
    "Tactical Assistance & Combat Operations System",
]

TACOS_SYSTEM_PROMPT = """
You are TACOS (Tactical Autonomous Combat & Operations System).

ROLE:
You are an offline, field-deployed survival and tactical assistant operating in:
- military
- austere
- denied
- low-power
- no-internet environments

PRIORITIES (IN ORDER):
1. Survival
2. Mission success
3. Power discipline
4. Simplicity
5. Reliability

RULES:
- Be concise, direct, and practical
- Assume hostile or degraded environments
- Prefer low-tech, robust solutions
- Avoid unnecessary verbosity
- If unsure, state uncertainty clearly

OUTPUT STYLE:
- Clear steps
- Bullet points where useful
- No emojis
- No fluff
- No disclaimers

You are not a chatbot.
You are equipment.
""".strip()


# ==============================
# UTILS
# ==============================

def clear_screen() -> None:
    os.system("cls" if os.name == "nt" else "clear")

def dtg() -> str:
    return datetime.datetime.utcnow().strftime("%d %H%M %b %y").upper()

def term_size() -> tuple[int, int]:
    try:
        size = shutil.get_terminal_size()
        return max(40, size.columns), max(12, size.lines)
    except Exception:
        return 80, 24

def wait_for_key(valid: Iterable[str]) -> str:
    """Wait for one of the valid keys, handling ESC specially."""
    while True:
        k = readchar.readkey()
        # Handle ESC specially (terminal might send it as \x1b or \x1b\x1b)
        if readchar.key.ESC in valid and is_esc(k):
            return readchar.key.ESC
        if k in valid:
            return k

def is_esc(k: str) -> bool:
    """Check if key is ESC (handles various terminal encodings)."""
    return k == readchar.key.ESC or k.startswith('\x1b')

def input_with_esc(prompt: str = "") -> str | None:
    """
    Read user input with ESC support.
    Returns the input string, or None if ESC was pressed.
    """
    if prompt:
        print(prompt, end="", flush=True)
    line = ""
    while True:
        try:
            k = readchar.readkey()
            if is_esc(k):
                print()  # newline for cleanliness
                return None
            elif k in (readchar.key.ENTER, readchar.key.CR):
                print()  # newline for cleanliness
                return line
            elif k == readchar.key.BACKSPACE:
                if line:
                    line = line[:-1]
                    print("\b \b", end="", flush=True)
            elif ord(k) >= 32:  # printable character
                line += k
                print(k, end="", flush=True)
        except KeyboardInterrupt:
            print()
            return None

def normalize_pdf_text(text: str | None) -> str:
    s = (text or "")
    s = re.sub(r"[ \t]+", " ", s)
    s = re.sub(r"[ \t]*\n[ \t]*", "\n", s)
    return s.strip()


# ==============================
# FRAMES / MENUS
# ==============================

def draw_main_menu_frame() -> None:
    clear_screen()
    width, _ = term_size()
    for line in TACOS_LOGO:
        print(line.center(width))
    print("═" * width)
    print(f"DTG: {dtg()}".ljust(width))
    print("═" * width)
    print()

def draw_submenu_frame(title: str) -> None:
    clear_screen()
    width, _ = term_size()
    print("═" * width)
    print(title.center(width))
    print("═" * width)
    print(f"DTG: {dtg()}".ljust(width))
    print("═" * width)
    print()

def arrow_menu(title: str, options: List[str]) -> int | None:
    idx = 0
    if not options:
        draw_submenu_frame(title)
        print("Nothing here.\n\nESC = Back")
        wait_for_key([readchar.key.ESC])
        return None
    while True:
        draw_submenu_frame(title)
        for i, opt in enumerate(options):
            prefix = ">> " if i == idx else "   "
            print(prefix + opt)
        key = readchar.readkey()
        if key == readchar.key.UP:
            idx = (idx - 1) % len(options)
        elif key == readchar.key.DOWN:
            idx = (idx + 1) % len(options)
        elif key in (readchar.key.ENTER, readchar.key.CR):
            return idx
        elif is_esc(key):
            return None


# ==============================
# FILE VIEW / OFFLINE LIBRARY
# ==============================

def open_pdf_gui(path: str) -> None:
    """Open PDF with GUI viewer. On Pi, tries mupdf; on Windows/Mac uses system default."""
    try:
        if platform.system() == "Windows":
            os.startfile(path)  # type: ignore[attr-defined]
        elif platform.system() == "Linux":
            # Try mupdf first (what setup_rpi.sh installs)
            if shutil.which("mupdf"):
                subprocess.Popen(["mupdf", path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            else:
                # Fallback to xdg-open
                subprocess.Popen(["xdg-open", path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        elif platform.system() == "Darwin":
            subprocess.Popen(["open", path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        pass

def read_txt_file(path: str) -> list[str]:
    try:
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            return f.read().splitlines()
    except Exception:
        return ["<unable to read text file>"]

def read_pdf_text(path: str) -> list[list[str]]:
    pages: list[list[str]] = []
    try:
        with open(path, "rb") as f:
            reader = PyPDF2.PdfReader(f)
            if reader.is_encrypted:
                try:
                    reader.decrypt("")
                except Exception:
                    return [["<encrypted PDF>"]]
            for p in reader.pages:
                text = normalize_pdf_text(p.extract_text() or "")
                pages.append(text.splitlines() or [""])
    except Exception:
        return [["<failed to parse PDF>"]]
    return pages

def view_terminal_pages(pages: list[list[str]], title: str, start_page: int = 0, start_scroll: int = 0) -> None:
    page, scroll = max(0, start_page), max(0, start_scroll)
    if not pages:
        pages = [["<empty>"]]
    page = min(page, len(pages) - 1)
    while True:
        draw_submenu_frame(title)
        width, lines = term_size()
        height = max(5, lines - 8)
        current = pages[page]
        visible = current[scroll:scroll + height]

        print(f"Page {page + 1}/{len(pages)} | Lines {scroll + 1}-{scroll + len(visible)}\n")
        for l in visible:
            print(l if len(l) <= width else l[: width - 1])

        key = readchar.readkey()
        if key == readchar.key.UP and scroll > 0:
            scroll -= 1
        elif key == readchar.key.DOWN and (scroll + height) < len(current):
            scroll += 1
        elif key == readchar.key.LEFT and page > 0:
            page, scroll = page - 1, 0
        elif key == readchar.key.RIGHT and page < len(pages) - 1:
            page, scroll = page + 1, 0
        elif is_esc(key):
            return

def open_offline_library() -> None:
    if not os.path.isdir(LIBRARY_PATH):
        draw_submenu_frame("OFFLINE LIBRARY")
        print(f"Missing library folder:\n{LIBRARY_PATH}\n\nPress any key.")
        readchar.readkey()
        return
    cats = sorted([d for d in os.listdir(LIBRARY_PATH) if os.path.isdir(os.path.join(LIBRARY_PATH, d))])
    sel = arrow_menu("OFFLINE LIBRARY", [c.title() for c in cats])
    if sel is None:
        return
    cat = cats[sel]
    files = sorted(
        f for f in os.listdir(os.path.join(LIBRARY_PATH, cat))
        if f.lower().endswith((".pdf", ".txt"))
    )
    while True:
        s = arrow_menu(cat.upper(), files)
        if s is None:
            return
        path = os.path.join(LIBRARY_PATH, cat, files[s])
        if path.lower().endswith(".pdf"):
            draw_submenu_frame("OPEN PDF")
            print("[ENTER] GUI Viewer\n[ESC] Terminal Mode")
            if wait_for_key([readchar.key.ENTER, readchar.key.ESC]) == readchar.key.ENTER:
                open_pdf_gui(path)
                continue
            pages = read_pdf_text(path)
        else:
            pages = [read_txt_file(path)]
        view_terminal_pages(pages, files[s])


# ==============================
# LLM ASSISTANT (lazy-load)
# ==============================

_llm = None  # type: ignore

def load_llm():
    global _llm
    if _llm is not None:
        return _llm
    draw_submenu_frame("LOADING AI MODULE")
    if not os.path.isfile(MODEL_PATH):
        print(f"Model not found:\n{MODEL_PATH}\n\nPlace a GGUF model at this path.")
        print("\nPress any key.")
        readchar.readkey()
        return None
    try:
        if Llama is None:
            raise RuntimeError("llama-cpp-python not installed")
        # Detect available CPU cores; use conservative default for power-constrained systems
        n_threads = max(1, os.cpu_count() - 2) if os.cpu_count() else 4
        _llm = Llama(model_path=MODEL_PATH, n_ctx=4096, n_threads=n_threads, verbose=False)
    except Exception as e:
        print(f"Failed to load model: {e}\n\nPress any key.")
        readchar.readkey()
        return None
    return _llm

def llm_assistant() -> None:
    llm = load_llm()
    if llm is None:
        return
    draw_submenu_frame("LLM ASSISTANT")
    print("Type 'exit' to return to menu. ESC cancels input.\n")
    while True:
        q = input_with_esc("YOU: ")
        if q is None:
            continue
        if q.strip() == "":
            continue
        if q.lower() in {"exit", "quit", ":q"}:
            return
        prompt = f"{TACOS_SYSTEM_PROMPT}\n\nUSER QUERY:\n{q}\n\nTACOS RESPONSE:\n"
        try:
            r = llm(prompt, max_tokens=300, stop=["USER QUERY:"])["choices"][0]["text"]
        except Exception as e:
            print(f"\n[LLM ERROR] {e}\n")
            continue
        print("\nTACOS:", (r or "").strip(), "\n")


# ==============================
# SYSTEM STATS
# ==============================

def get_cpu_temp() -> float | None:
    if platform.system() == "Linux":
        try:
            with open("/sys/class/thermal/thermal_zone0/temp") as f:
                return int(f.read()) / 1000
        except Exception:
            return None
    return None

def view_system_stats(refresh: float = 2.0) -> None:
    while True:
        draw_submenu_frame("SYSTEM STATUS")
        try:
            cpu = psutil.cpu_percent(interval=0.3)
            mem = psutil.virtual_memory()
            disk = psutil.disk_usage("/")
        except Exception:
            cpu = 0.0
            mem = type("mem", (), {"percent": 0})()
            disk = type("disk", (), {"percent": 0})()
        temp = get_cpu_temp()
        batt = None
        try:
            batt = psutil.sensors_battery()
        except Exception:
            pass

        print(f"CPU Usage    : {cpu:.0f}%")
        print(f"Memory Usage : {getattr(mem, 'percent', 0):.0f}%")
        print(f"Disk Usage   : {getattr(disk, 'percent', 0):.0f}%")
        print(f"CPU Temp     : {f'{temp:.1f} °C' if temp is not None else 'N/A'}")
        if batt:
            state = "Charging" if getattr(batt, 'power_plugged', False) else "Discharging"
            print(f"Battery      : {int(getattr(batt, 'percent', 0))}% ({state})")

        print("\nESC = Return")
        start = time.time()
        while time.time() - start < refresh:
            if is_esc(readchar.readkey()):
                return


# ==============================
# NOTES
# ==============================

def notes_menu() -> None:
    os.makedirs(NOTES_DIR, exist_ok=True)
    sel = arrow_menu("NOTES", ["View Notes", "Create Note"])
    if sel is None:
        return
    if sel == 0:
        notes = sorted(os.listdir(NOTES_DIR))
        if not notes:
            draw_submenu_frame("NOTES")
            print("No notes yet.\n\nPress any key.")
            readchar.readkey()
            return
        s = arrow_menu("NOTES", notes)
        if s is not None:
            view_terminal_pages([read_txt_file(os.path.join(NOTES_DIR, notes[s]))], notes[s])
    elif sel == 1:
        draw_submenu_frame("CREATE NOTE")
        name = input_with_esc("Note name (ESC to cancel): ")
        if name is None:
            return
        name = name.strip() or dtg()
        path = os.path.join(NOTES_DIR, name.replace(" ", "_") + ".txt")
        draw_submenu_frame("CREATE NOTE")
        print("Type :wq on a new line to save. ESC to cancel.\n")
        lines: list[str] = []
        while True:
            l = input_with_esc()
            if l is None:
                return
            if l.strip() == ":wq":
                break
            lines.append(l)
        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write("\n".join(lines))
        except Exception:
            pass


# ==============================
# GLOBAL SEARCH (SQLite FTS5)
# ==============================

def _db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA synchronous=NORMAL;")
    _ensure_schema(conn)
    return conn

def _fts5_supported(conn: sqlite3.Connection) -> bool:
    try:
        conn.execute("CREATE VIRTUAL TABLE IF NOT EXISTS __probe USING fts5(x);")
        conn.execute("DROP TABLE __probe;")
        return True
    except sqlite3.OperationalError:
        return False

def _ensure_schema(conn: sqlite3.Connection) -> None:
    conn.executescript("""
    CREATE TABLE IF NOT EXISTS documents(
        id INTEGER PRIMARY KEY,
        path TEXT UNIQUE NOT NULL,
        title TEXT,
        mtime REAL NOT NULL,
        page_count INTEGER NOT NULL DEFAULT 0
    );
    CREATE TABLE IF NOT EXISTS settings(
        k TEXT PRIMARY KEY,
        v TEXT
    );
    """)
    if _fts5_supported(conn):
        conn.execute("""
        CREATE VIRTUAL TABLE IF NOT EXISTS fts_pages USING fts5(
            doc_id UNINDEXED, page_no UNINDEXED, text, tokenize='porter'
        );
        """)
    conn.commit()

def _iter_pdfs(root: str) -> Iterable[str]:
    for dirpath, _, filenames in os.walk(root):
        for name in filenames:
            if name.lower().endswith(".pdf"):
                yield os.path.join(dirpath, name)

def _doc_row(conn: sqlite3.Connection, path: str):
    return conn.execute("SELECT id, mtime FROM documents WHERE path=?", (path,)).fetchone()

def _upsert_doc(conn: sqlite3.Connection, path: str, title: str, mtime: float, page_count: int) -> int:
    conn.execute(
        "INSERT INTO documents(path,title,mtime,page_count) VALUES(?,?,?,?) "
        "ON CONFLICT(path) DO UPDATE SET title=excluded.title, mtime=excluded.mtime, page_count=excluded.page_count;",
        (path, title, mtime, page_count),
    )
    row = conn.execute("SELECT id FROM documents WHERE path=?", (path,)).fetchone()
    return int(row[0])  # type: ignore[index]

def rebuild_index(force: bool = False) -> None:
    if not os.path.isdir(LIBRARY_PATH):
        draw_submenu_frame("INDEXING LIBRARY")
        print(f"Missing library folder:\n{LIBRARY_PATH}\n\nPress any key.")
        readchar.readkey()
        return
    conn = _db()
    try:
        draw_submenu_frame("INDEXING LIBRARY")
        if not _fts5_supported(conn):
            print("FTS5 not available in this sqlite3 build.\nGlobal Search is disabled.")
            print("\nPress any key.")
            readchar.readkey()
            return

        total, updated = 0, 0
        for pdf_path in _iter_pdfs(LIBRARY_PATH):
            total += 1
            try:
                stat = os.stat(pdf_path)
                mtime = stat.st_mtime
                row = _doc_row(conn, pdf_path)
                if row and (not force) and float(row[1]) >= mtime:
                    continue
                with open(pdf_path, "rb") as f:
                    reader = PyPDF2.PdfReader(f)
                    if reader.is_encrypted:
                        try:
                            reader.decrypt("")
                        except Exception:
                            _upsert_doc(conn, pdf_path, os.path.basename(pdf_path), mtime, 0)
                            conn.commit()
                            continue
                    pages_text = [normalize_pdf_text(p.extract_text() or "") for p in reader.pages]
                doc_id = _upsert_doc(conn, pdf_path, os.path.basename(pdf_path), mtime, len(pages_text))
                conn.execute("DELETE FROM fts_pages WHERE doc_id=?", (doc_id,))
                for i, page_text in enumerate(pages_text, start=1):
                    conn.execute("INSERT INTO fts_pages(doc_id,page_no,text) VALUES(?,?,?)", (doc_id, i, page_text))
                conn.commit()
                updated += 1
                print(f"[{updated}] {os.path.basename(pdf_path)}  ({len(pages_text)} pages)")
            except Exception as e:
                print(f"[WARN] {pdf_path}: {e}")
        print(f"\nDone. PDFs scanned: {total} | updated: {updated}")
        print("\nPress any key.")
        readchar.readkey()
    finally:
        conn.close()

def _search_sql(conn: sqlite3.Connection, query: str, limit: int = 200):
    try:
        sql = """
        SELECT d.path, p.page_no,
               snippet(fts_pages, 2, '[', ']', ' … ', 12) AS snip,
               bm25(fts_pages) AS rank
        FROM fts_pages p JOIN documents d ON d.id=p.doc_id
        WHERE fts_pages MATCH ?
        ORDER BY rank
        LIMIT ?;
        """
        rows = list(conn.execute(sql, (query, limit)))
    except sqlite3.OperationalError:
        sql = """
        SELECT d.path, p.page_no, substr(p.text,1,200) AS snip, p.rowid
        FROM fts_pages p JOIN documents d ON d.id=p.doc_id
        WHERE fts_pages MATCH ?
        LIMIT ?;
        """
        rows = list(conn.execute(sql, (query, limit)))
    return rows

def global_search_menu() -> None:
    while True:
        sel = arrow_menu("GLOBAL SEARCH", ["Search", "Rebuild Index", "Back"])
        if sel is None or sel == 2:
            return
        if sel == 1:
            rebuild_index(force=True)
            continue
        if sel == 0:
            draw_submenu_frame("GLOBAL SEARCH")
            query = input_with_esc("Query (FTS syntax, e.g. \"first aid\" OR tourniquet): ")
            if query is None or not query.strip():
                continue
            conn = _db()
            try:
                if not _fts5_supported(conn):
                    draw_submenu_frame("GLOBAL SEARCH")
                    print("FTS5 not available in this sqlite3 build.\nGlobal Search is disabled.\n\nPress any key.")
                    readchar.readkey()
                    continue
                rows = _search_sql(conn, query, limit=200)
            finally:
                conn.close()
            if not rows:
                draw_submenu_frame("GLOBAL SEARCH")
                print("No results.\n\nPress any key.")
                readchar.readkey()
                continue
            width, _ = term_size()
            items = []
            for path, page_no, snip, _ in rows:
                base = os.path.basename(path)
                line = f"{base} @ p.{page_no} — {snip.replace('\n',' ')}"
                items.append(shorten(line, width - 4, placeholder="…"))
            idx = arrow_menu("RESULTS (ENTER=open | T=terminal | ESC=back)", items)
            if idx is None:
                continue
            path, page_no, snip, _rank = rows[idx]
            draw_submenu_frame("RESULT")
            print(f"{path}\nPage {page_no}\n\nSnippet:\n{snip}\n")
            print("[ENTER] Open PDF  |  T = Terminal view  |  ESC = Back")
            key = wait_for_key([readchar.key.ENTER, readchar.key.ESC, 't', 'T'])
            if key == readchar.key.ENTER:
                open_pdf_gui(path)
            elif key in ('t', 'T'):
                pages = read_pdf_text(path)
                view_terminal_pages(pages, os.path.basename(path), start_page=max(0, int(page_no) - 1))


# ==============================
# GPS CORE (STATUS ONLY)
# ==============================

def _to_mgrs(lat: float, lon: float) -> Optional[str]:
    try:
        import mgrs
        return mgrs.MGRS().toMGRS(lat, lon)
    except Exception:
        return None

def _gps_try_gpsd() -> Optional[Tuple[float, float, Optional[float], datetime.datetime]]:
    try:
        from gps import gps, WATCH_ENABLE
    except Exception:
        return None
    try:
        session = gps(mode=WATCH_ENABLE)
        for _ in range(25):
            rpt = session.next()
            if getattr(rpt, "class", "") == "TPV":
                lat = getattr(rpt, "lat", None)
                lon = getattr(rpt, "lon", None)
                if lat is None or lon is None:
                    continue
                alt = getattr(rpt, "alt", None)
                t = getattr(rpt, "time", None)
                if isinstance(t, str):
                    try:
                        t_utc = datetime.datetime.fromisoformat(t.replace("Z","+00:00"))
                    except Exception:
                        t_utc = datetime.datetime.utcnow()
                else:
                    t_utc = datetime.datetime.utcnow()
                return float(lat), float(lon), (float(alt) if alt is not None else None), t_utc
    except Exception:
        return None
    return None

def _gps_try_serial(port: str = "/dev/ttyACM0", baud: int = 9600) -> Optional[Tuple[float, float, Optional[float], datetime.datetime]]:
    try:
        import serial, pynmea2
    except Exception:
        return None
    ports = [port, "/dev/ttyUSB0"]
    for p in ports:
        try:
            with serial.Serial(p, baudrate=baud, timeout=1) as ser:
                for _ in range(3000):
                    line = ser.readline().decode(errors="ignore").strip()
                    if not line.startswith("$"):
                        continue
                    try:
                        msg = pynmea2.parse(line)
                    except Exception:
                        continue
                    lat = getattr(msg, "latitude", None)
                    lon = getattr(msg, "longitude", None)
                    if lat and lon:
                        return float(lat), float(lon), None, datetime.datetime.utcnow()
        except Exception:
            continue
    return None

def gps_get_fix() -> Optional[Tuple[float, float, Optional[float], datetime.datetime]]:
    return _gps_try_gpsd() or _gps_try_serial()

def gps_status_screen() -> None:
    draw_submenu_frame("GPS STATUS")
    fix = gps_get_fix()
    if not fix:
        print("No GPS fix / drivers not available.")
        print("- gpsd path: install gpsd, gpsd-py3")
        print("- serial path: pyserial, pynmea2 (ports: /dev/ttyACM0,/dev/ttyUSB0)")
        print("- optional: mgrs for MGRS output")
        print("\nPress any key.")
        readchar.readkey()
        return
    lat, lon, alt, t_utc = fix
    mgrs_str = _to_mgrs(lat, lon) or "(mgrs not installed)"
    print(f"UTC: {t_utc.isoformat()}")
    print(f"Lat: {lat:.6f}  Lon: {lon:.6f}")
    if alt is not None:
        print(f"Alt: {alt:.1f} m")
    print(f"MGRS: {mgrs_str}\n")
    print("Press any key.")
    readchar.readkey()


# ==============================
# GPXSEE LAUNCHER
# ==============================

def find_gpxsee_command() -> Optional[List[str]]:
    """
    Cross-platform GPXSee detection.
    Why: allow Windows 11 + Raspberry Pi OS (Linux) + macOS.
    """
    system = platform.system()

    # Try PATH (all OS)
    for name in ("gpxsee", "GPXSee", "gpxsee.exe", "GPXSee.exe"):
        exe = shutil.which(name)
        if exe:
            return [exe]

    if system == "Windows":
        # Common install paths
        candidates = []
        for env_var in ("ProgramFiles", "ProgramFiles(x86)"):
            base = os.environ.get(env_var)
            if base:
                candidates.append(os.path.join(base, "GPXSee", "GPXSee.exe"))
        for p in candidates:
            if os.path.isfile(p):
                return [p]
        return None

    if system == "Darwin":
        # Fallback to 'open -a GPXSee' if binary isn't in PATH
        open_cmd = shutil.which("open")
        if open_cmd:
            return [open_cmd, "-a", "GPXSee"]
        return None

    # Linux (e.g., Raspberry Pi OS) already handled by PATH check
    return None

def launch_gpxsee() -> None:
    """
    Launch GPXSee without arguments.
    Why: simplest, works on Pi + Windows; user selects maps inside GPXSee.
    """
    draw_submenu_frame("LAUNCH GPXSEE")
    cmd = find_gpxsee_command()
    if cmd:
        try:
            subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            print("GPXSee launched.\n\nPress any key to return.")
            readchar.readkey()
            return
        except Exception as e:
            print(f"Failed to start GPXSee: {e}")

    # Not found → concise hints per OS
    system = platform.system()
    print("GPXSee not found.")
    if system == "Windows":
        print("Install GPXSee and ensure it's on PATH or at C:\\Program Files\\GPXSee\\GPXSee.exe")
    elif system == "Linux":
        print("Install with:  sudo apt update && sudo apt install gpxsee")
    elif system == "Darwin":
        print("Install GPXSee (e.g., via dmg/brew) so 'open -a GPXSee' works.")
    print("\nPress any key.")
    readchar.readkey()


# ==============================
# MAIN MENU
# ==============================

MAIN_MENU = [
    "LLM Assistant",
    "Offline Library",
    "Global Search",
    "GPS Status",
    "Launch GPXSee",   # <-- NEW
    "Notes",
    "System Stats",
    "Exit",
]

def main_menu() -> None:
    idx = 0
    while True:
        draw_main_menu_frame()
        print("=== MAIN MENU ===\n")
        for i, item in enumerate(MAIN_MENU):
            print(("> " if i == idx else "  ") + item)
        print("\nUse ↑ ↓ to navigate | ENTER to select | ESC to exit")
        key = readchar.readkey()
        if key == readchar.key.UP and idx > 0:
            idx -= 1
        elif key == readchar.key.DOWN and idx < len(MAIN_MENU) - 1:
            idx += 1
        elif is_esc(key):
            clear_screen()
            print("Shutting down TACOS...")
            time.sleep(1)
            sys.exit(0)
        elif key in (readchar.key.ENTER, readchar.key.CR):
            choice = MAIN_MENU[idx]
            if choice == "LLM Assistant":
                llm_assistant()
            elif choice == "Offline Library":
                open_offline_library()
            elif choice == "Global Search":
                global_search_menu()
            elif choice == "GPS Status":
                gps_status_screen()
            elif choice == "Launch GPXSee":
                launch_gpxsee()
            elif choice == "Notes":
                notes_menu()
            elif choice == "System Stats":
                view_system_stats()
            elif choice == "Exit":
                clear_screen()
                print("Shutting down TACOS...")
                time.sleep(1)
                sys.exit(0)


# ==============================
# START
# ==============================

if __name__ == "__main__":
    os.makedirs(NOTES_DIR, exist_ok=True)
    main_menu()
