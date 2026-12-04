"""ZENiX Bridge — kern: project <-> Excel, zonder Google.

Een .rbtproject is AES-256-GCM (nonce = sleutel) rond een zip met
<naam>.rbproject (Java-serialized Configuration) + project.properties + fb/.
Python doet crypto en zip, Java doet enkel de (de)serialisatie.
"""
import base64
import glob
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

APP_DIR = os.path.dirname(os.path.abspath(__file__))
BASE = getattr(sys, "_MEIPASS", os.path.dirname(APP_DIR))
FROZEN = bool(getattr(sys, "frozen", False))
EXE_DIR = os.path.dirname(sys.executable) if FROZEN else os.path.dirname(APP_DIR)
SHEET = "_zenix_base"          # verborgen tabblad met de originele container
CHUNK = 45000                  # tekens per cel (Google/Excel limiet is 32767)


def res(*parts):
    return os.path.join(BASE, *parts)


APP_LIB = res("app", "lib")


def _has_lib_or_ext(path):
    return (os.path.isdir(os.path.join(path, "lib"))
            or os.path.isdir(os.path.join(path, "ext")))


def _module_dirs():
    """Kandidaat-<installatie>/ringbustool/modules-mappen van de RingBus Tool.

    RINGBUSTOOL_HOME mag naar de installatiemap, naar de ringbustool-map zelf of
    naar de modules-map wijzen. Van die kandidaten komt de eerste bestaande map
    met een lib/- of ext/-submap vooraan; daarna de vaste installatiepaden.
    """
    cands = []
    env = os.environ.get("RINGBUSTOOL_HOME")
    if env:
        env_cands = [os.path.join(env, "ringbustool", "modules"),
                     os.path.join(env, "modules"),
                     env]
        preferred = [m for m in env_cands if _has_lib_or_ext(m)]
        if preferred:
            cands.append(preferred[0])
            cands += [m for m in env_cands if m != preferred[0]]
        else:
            cands += env_cands
    if os.name == "nt":
        for base in (os.environ.get("ProgramFiles", r"C:\Program Files"),
                     os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")):
            cands += glob.glob(os.path.join(base, "EuroICC", "RingBusTool*",
                                            "ringbustool", "modules"))
    else:
        cands += glob.glob(os.path.join(BASE, "vendor", "RingBusTool*", "*",
                                        "ringbustool", "modules"))
        cands += glob.glob("/opt/RingBusTool*/ringbustool/modules")
        cands += glob.glob("/opt/euroicc*/ringbustool/modules")
    seen, out = set(), []
    for m in cands:
        key = os.path.normcase(os.path.abspath(m))
        if key not in seen:
            seen.add(key)
            out.append(m)
    return out


JAR_OK = "ok"
JAR_MISSING = "missing"
JAR_INVALID = "invalid"
JAR_UNREADABLE = "unreadable"

VENDOR_JAR_CLASS = "com/euroicc/ringbus/config/Configuration.class"


def validate_vendor_jar(path):
    """Is dit een vendor-jar? Herken aan de klassen, niet aan de naam.

    Retourneert (geldig, reden) met reden in {ok, missing, invalid, unreadable}.
    Een niet-zip-bestand is ongeldig; een bestand dat niet gelezen kan worden
    (map, rechten, I/O-fout) is onleesbaar. Die twee vragen een andere actie
    van de gebruiker.
    """
    if not path or not os.path.exists(path):
        return False, JAR_MISSING
    if os.path.isdir(path):
        return False, JAR_UNREADABLE
    try:
        with zipfile.ZipFile(path) as z:
            names = z.namelist()
    except zipfile.BadZipFile:
        return False, JAR_INVALID
    except OSError:
        return False, JAR_UNREADABLE
    return (True, JAR_OK) if VENDOR_JAR_CLASS in names else (False, JAR_INVALID)


def _jar_sha256(path):
    try:
        import hashlib
        h = hashlib.sha256()
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(65536), b""):
                h.update(chunk)
        return h.hexdigest()
    except OSError:
        return None


def _modules_from_root(root):
    """Geef de modules-map onder een installatiemap, of None."""
    for rel in (("ringbustool", "modules"), ("modules",)):
        cand = os.path.join(root, *rel)
        if os.path.isdir(cand):
            return cand
    return None


def _fixed_install_roots():
    """Modules-mappen op vaste installatielocaties (geen registry: zie ADR 0005)."""
    roots = []
    if os.name == "nt":
        for base in (os.environ.get("ProgramFiles", r"C:\Program Files"),
                     os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")):
            roots += glob.glob(os.path.join(base, "EuroICC", "RingBusTool*"))
    else:
        roots += glob.glob(os.path.join(BASE, "vendor", "RingBusTool*", "*"))
        roots += glob.glob("/opt/RingBusTool*")
        roots += glob.glob("/opt/euroicc*")
    out = []
    for root in sorted(roots):
        modules = _modules_from_root(root)
        if modules:
            out.append(modules)
    return out


def _running_tool_modules():
    """Modules-map van een lopende RingBusTool.exe (Windows)."""
    if os.name != "nt":
        return []
    try:
        import ctypes
        from ctypes import wintypes

        psapi = ctypes.WinDLL("psapi")
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        arr = (wintypes.DWORD * 4096)()
        needed = wintypes.DWORD()
        if not psapi.EnumProcesses(ctypes.byref(arr), ctypes.sizeof(arr),
                                   ctypes.byref(needed)):
            return []
        count = needed.value // ctypes.sizeof(wintypes.DWORD)
        out = []
        for pid in arr[:count]:
            handle = kernel32.OpenProcess(0x1000, False, pid)  # QUERY_LIMITED_INFORMATION
            if not handle:
                continue
            try:
                buf = ctypes.create_unicode_buffer(32768)
                size = wintypes.DWORD(len(buf))
                if kernel32.QueryFullProcessImageNameW(handle, 0, buf, ctypes.byref(size)):
                    exe = buf.value
                    if os.path.basename(exe).lower() == "ringbustool.exe":
                        modules = _modules_from_root(os.path.dirname(exe))
                        if modules:
                            out.append(modules)
            finally:
                kernel32.CloseHandle(handle)
        return out
    except Exception:
        return []


def _path_modules():
    """Modules-map wanneer RingBusTool.exe via PATH bereikbaar is."""
    exe = shutil.which("RingBusTool.exe") or shutil.which("RingBusTool")
    if not exe:
        return []
    modules = _modules_from_root(os.path.dirname(os.path.abspath(exe)))
    return [modules] if modules else []


def _candidates_in_modules(modules):
    """Kandidaten in vaste orde: ext vóór lib, plain vóór versioned."""
    out = []
    for folder in (os.path.join(modules, "ext"),
                   os.path.join(modules, "lib"),
                   modules):
        plain = os.path.join(folder, "configuration.jar")
        if os.path.exists(plain):
            out.append(plain)
        out += sorted(glob.glob(os.path.join(folder, "configuration-*.jar")))
    return out


def candidates_in_tree(root):
    """Kandidaten onder een door de gebruiker aangewezen map (max één niveau diep)."""
    roots = [root,
             os.path.join(root, "ringbustool", "modules"),
             os.path.join(root, "modules")]
    out = []
    for mod in roots:
        if os.path.isdir(mod):
            for path in _candidates_in_modules(mod):
                if path not in out:
                    out.append(path)
    return out


def _candidate_record(path, source):
    valid, reason = validate_vendor_jar(path)
    try:
        mtime = os.path.getmtime(path)
    except OSError:
        mtime = None
    return {"path": path, "source": source, "valid": valid, "reason": reason,
            "mtime": mtime, "sha256": _jar_sha256(path) if valid else None}


class VendorJarError(RuntimeError):
    """De vendor-jar ontbreekt of is ongeldig; de GUI toont hiervoor de banner."""


class VendorJarResolution:
    """Resultaat van de detectie: één seam voor GUI, CLI en zelftest."""

    def __init__(self, path=None, source="none", valid=False, reason=JAR_MISSING,
                 candidates=None):
        self.path = path
        self.source = source
        self.valid = valid
        self.reason = reason
        self.candidates = candidates or []

    def as_dict(self):
        return {"path": self.path, "source": self.source, "valid": self.valid,
                "reason": self.reason, "candidates": self.candidates}


def resolve_vendor_jar(config=None, env=None, module_probes=None):
    """Vind en valideer de vendor-jar in de vaste orde.

    env -> bewaarde keuze -> RINGBUSTOOL_HOME -> vaste paden -> lopend proces
    -> PATH -> app/lib. Een expliciet gezette bron (env of bewaarde keuze) die
    ongeldig is, valt niet terug: de gebruiker koos die bewust (ADR 0004).
    """
    env = os.environ if env is None else env
    candidates = []

    explicit = []
    env_jar = (env.get("ZENIX_VENDOR_JAR") or "").strip()
    if env_jar:
        explicit.append((env_jar, "env"))
    saved = (config or {}).get("vendor_jar") if isinstance(config, dict) else None
    if saved:
        explicit.append((saved, "config"))

    for path, source in explicit:
        record = _candidate_record(path, source)
        candidates.append(record)
        if record["valid"]:
            return VendorJarResolution(path, source, True, JAR_OK, candidates)
        return VendorJarResolution(path, source, False, record["reason"], candidates)

    modules = []
    home = (env.get("RINGBUSTOOL_HOME") or "").strip()
    if home:
        for form in (home, os.path.join(home, "ringbustool", "modules"),
                     os.path.join(home, "modules")):
            if os.path.isdir(form):
                modules.append((form, "ringbustool_home"))
    if module_probes is None:
        module_probes = ((_fixed_install_roots, "install_path"),
                         (_running_tool_modules, "running_process"),
                         (_path_modules, "path"))
    for probe in module_probes:
        if isinstance(probe, tuple):
            probe, label = probe
        else:
            label = "modules"
        try:
            modules += [(m, label) for m in probe()]
        except Exception:
            continue

    seen = set()
    first_valid = None
    for mod, source in modules:
        key = os.path.normcase(os.path.abspath(mod))
        if key in seen:
            continue
        seen.add(key)
        for path in _candidates_in_modules(mod):
            record = _candidate_record(path, source)
            candidates.append(record)
            if record["valid"] and first_valid is None:
                first_valid = record

    for path in _candidates_in_modules(APP_LIB):
        record = _candidate_record(path, "app_lib")
        candidates.append(record)
        if record["valid"] and first_valid is None:
            first_valid = record

    if first_valid:
        return VendorJarResolution(first_valid["path"], first_valid["source"], True,
                                   JAR_OK, candidates)

    invalid = [c for c in candidates if c["reason"] == JAR_INVALID]
    unreadable = [c for c in candidates if c["reason"] == JAR_UNREADABLE]
    if invalid:
        return VendorJarResolution(invalid[0]["path"], invalid[0]["source"], False,
                                   JAR_INVALID, candidates)
    if unreadable:
        return VendorJarResolution(unreadable[0]["path"], unreadable[0]["source"], False,
                                   JAR_UNREADABLE, candidates)
    return VendorJarResolution(None, "none", False, JAR_MISSING, candidates)


def vendor_jar():
    """Pad naar de geldige vendor-jar, of RuntimeError met de reden."""
    resolution = resolve_vendor_jar(config=load_config())
    if resolution.valid:
        return resolution.path
    if resolution.reason == JAR_INVALID:
        raise VendorJarError(
            "Het gevonden bestand is geen RingBus Tool-bibliotheek "
            f"({resolution.path}). Kies configuration.jar uit de RingBus Tool-installatie.")
    if resolution.reason == JAR_UNREADABLE:
        raise VendorJarError(
            f"De RingBus Tool-bibliotheek kan niet gelezen worden ({resolution.path}).")
    raise VendorJarError(
        "RingBus Tool vendor-bibliotheek (configuration-*.jar) niet gevonden. "
        "Installeer de RingBus Tool, zet RINGBUSTOOL_HOME naar de installatiemap "
        "of wijs de vendor-jar aan.")


# ------------------------------------------------------------ configuratie --

CONFIG_FILENAME = "config.json"


def config_dir():
    """Per-gebruiker configuratiemap (ADR 0001)."""
    if os.name == "nt":
        base = os.environ.get("APPDATA") or os.path.expanduser(r"~\AppData\Roaming")
        return os.path.join(base, "ZENiX Bridge")
    base = os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config")
    return os.path.join(base, "zenix-bridge")


def config_path():
    return os.path.join(config_dir(), CONFIG_FILENAME)


def load_config(path=None):
    """Lees de configuratie; een ontbrekend of corrupt bestand is een lege dict."""
    target = path or config_path()
    try:
        with open(target, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def save_config(config, path=None):
    """Schrijf de configuratie atomair, zodat een crash geen half bestand achterlaat."""
    target = path or config_path()
    os.makedirs(os.path.dirname(target), exist_ok=True)
    tmp = target + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=2, ensure_ascii=False)
        f.write("\n")
    os.replace(tmp, target)
    return target


def set_vendor_jar(jar_path, path=None):
    """Bewaar de aangewezen vendor-jar (absoluut pad)."""
    config = load_config(path)
    config["vendor_jar"] = os.path.abspath(jar_path)
    save_config(config, path)
    return config["vendor_jar"]


def forget_vendor_jar(path=None):
    """Vergeet enkel de vendor-jar-keuze; de rest van de configuratie blijft."""
    config = load_config(path)
    had = config.pop("vendor_jar", None) is not None
    save_config(config, path)
    return had


# ------------------------------------------------------------- foutmodel ----

VENDOR_JAR_MESSAGES = {
    "missing": "De RingBus Tool-bibliotheek is niet gevonden. Wijs ze aan of "
               "installeer de RingBus Tool.",
    "invalid": "Dit bestand is geen RingBus Tool-bibliotheek. Kies configuration.jar "
               "uit de RingBus Tool-installatie.",
    "unreadable": "De gekozen bibliotheek kan niet gelezen worden. Controleer of ze "
                  "niet vergrendeld is en of je rechten hebt.",
}


def message_for(reason):
    return VENDOR_JAR_MESSAGES.get(reason, VENDOR_JAR_MESSAGES["missing"])


ERROR_CODES = {
    "missing": "VENDOR_JAR_MISSING",
    "invalid": "VENDOR_JAR_INVALID",
    "unreadable": "VENDOR_JAR_UNREADABLE",
}


def error_code(reason):
    return ERROR_CODES.get(reason, "VENDOR_JAR_MISSING")


# ------------------------------------------------------ sessie (cache) ------

class VendorJarSession:
    """Houdt de detectie bij voor één app-sessie.

    De jar wordt bij het opstarten gevalideerd (één keer); `ensure()` geeft het
    gecachte antwoord terug zodat een conversie de zip niet opnieuw opent.
    `refresh()` is de enige weg naar een nieuwe meting ("Opnieuw zoeken", of na
    een fout tijdens de conversie).
    """

    def __init__(self, config=None, env=None):
        self._config = load_config() if config is None else config
        self._env = env
        self._resolution = resolve_vendor_jar(self._config, self._env)

    @property
    def resolution(self):
        return self._resolution

    def ensure(self):
        return self._resolution.valid

    def refresh(self, ignore_config=False):
        config = {} if ignore_config else self._config
        self._resolution = resolve_vendor_jar(config, self._env)
        return self._resolution

    def choose(self, jar_path):
        set_vendor_jar(jar_path)
        self._config = load_config()
        return self.refresh()

    def forget(self):
        forget_vendor_jar()
        self._config = load_config()
        return self.refresh()


# ------------------------------------------------------------ diepe scan ----

class ScanResult:
    def __init__(self, found=None, scanned=0, timed_out=False, cancelled=False):
        self.found = found or []
        self.scanned = scanned
        self.timed_out = timed_out
        self.cancelled = cancelled

    def as_dict(self):
        return {"found": self.found, "scanned": self.scanned,
                "timed_out": self.timed_out, "cancelled": self.cancelled}


SKIP_DIRS = {"windows", "$recycle.bin", "system volume information", "node_modules",
             ".git", "__pycache__", "appdata", "dist", "build"}


def local_fixed_drives():
    """Lokale vaste schijven; netwerkshares en USB doen niet mee (pas op vraag)."""
    if os.name == "nt":
        try:
            import ctypes
            kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
            mask = kernel32.GetLogicalDrives()
            drives = []
            for i in range(26):
                if mask & (1 << i):
                    root = f"{chr(65 + i)}:\\"
                    if kernel32.GetDriveTypeW(ctypes.c_wchar_p(root)) == 3:  # DRIVE_FIXED
                        drives.append(root)
            return drives
        except Exception:
            return []
    return ["/"]


def scan_for_vendor_jars(roots=None, max_depth=5, timeout=90, cancel=None,
                         progress=None, clock=None):
    """Zoek vendor-jars onder de lokale schijven, begrensd en annuleerbaar.

    `cancel` is een threading.Event; `clock` is injecteerbaar voor tests.
    """
    import time
    tick = clock or time.monotonic
    deadline = tick() + timeout
    result = ScanResult()
    for root in (roots if roots is not None else local_fixed_drives()):
        root = os.path.abspath(root)
        for dirpath, dirnames, _files in os.walk(root):
            rel = os.path.relpath(dirpath, root)
            depth = 0 if rel == "." else rel.count(os.sep) + 1
            dirnames[:] = [d for d in dirnames if d.lower() not in SKIP_DIRS]
            if depth >= max_depth:
                dirnames[:] = []
            result.scanned += 1
            if cancel is not None and cancel.is_set():
                result.cancelled = True
                return result
            if tick() > deadline:
                result.timed_out = True
                return result
            modules = os.path.join(dirpath, "ringbustool", "modules")
            if os.path.isdir(modules):
                for path in _candidates_in_modules(modules):
                    if validate_vendor_jar(path)[0] and path not in result.found:
                        result.found.append(path)
                dirnames[:] = []
            if progress is not None:
                progress(result.scanned, dirpath)
    return result


def jaxb_jar():
    """jaxb-api.jar: eerst app/lib (meegebundeld), dan lib/ en ext/ van de Tool."""
    bundled = os.path.join(APP_LIB, "jaxb-api.jar")
    if os.path.exists(bundled):
        return bundled
    for modules in _module_dirs():
        for sub in ("lib", "ext"):
            p = os.path.join(modules, sub, "jaxb-api.jar")
            if os.path.exists(p):
                return p
    raise RuntimeError(
        "jaxb-api.jar niet gevonden (app/lib ontbreekt of is onvolledig). "
        "Herinstalleer de app; een losse RingBus Tool-installatie is niet nodig.")


_jaxb_jar = jaxb_jar


def jars():
    return [vendor_jar(), jaxb_jar()]


def java_exe():
    bundled = res("app", "jre", "bin", "java.exe" if os.name == "nt" else "java")
    if os.path.exists(bundled):
        return bundled
    found = shutil.which("java")
    if found:
        return found
    raise RuntimeError("Java niet gevonden (bundled JRE ontbreekt en java staat niet in PATH).")


def classpath():
    sep = ";" if os.name == "nt" else ":"
    return sep.join([res("app", "build")] + jars())


# ---------------- sleutels ----------------

def _key_paths():
    paths = [os.path.join(EXE_DIR, "keys.txt"),
             os.path.join(EXE_DIR, ".secrets", "project.key"),
             os.path.join(EXE_DIR, "key.txt"),
             os.path.join(os.environ.get("APPDATA", ""), "ZENiX", "keys.txt")]
    return [p for p in paths if p]


def load_keys():
    keys = []
    env = os.environ.get("ZENIX_KEY", "").strip()
    if env:
        keys.append(env)
    for p in _key_paths():
        if os.path.exists(p):
            for line in open(p, encoding="utf-8"):
                line = line.split("#")[0].strip()
                if line:
                    keys.append(line)
    out = []
    for k in keys:
        h = k.replace("KEY=", "").replace(" ", "").replace(":", "").strip()
        try:
            b = bytes.fromhex(h)
        except ValueError:
            continue
        if len(b) in (16, 24, 32) and b not in out:
            out.append(b)
    return out


def key_id(k: bytes) -> str:
    import hashlib
    return hashlib.sha256(k).hexdigest()[:12]


def decrypt(blob: bytes):
    """Probeer alle sleutels; geeft (sleutel, plaintext)."""
    keys = load_keys()
    if not keys:
        raise KeyError("Geen sleutel gevonden. Zet je sleutel in keys.txt naast de app.")
    for k in keys:
        try:
            return k, AESGCM(k).decrypt(k, blob, None)
        except Exception:
            continue
    raise KeyError("Geen van de %d sleutels in keys.txt opent dit project." % len(keys))


# ---------------- java ----------------

def _java(*args):
    cmd = [java_exe(), "-cp", classpath(), "ZenixTool", *args]
    p = subprocess.run(cmd, capture_output=True, text=True, errors="replace")
    if p.returncode != 0:
        raise RuntimeError((p.stderr or p.stdout or "java faalde").strip()[-800:])
    return p.stdout


def _find_cfg(folder):
    hits = [os.path.join(r, f) for r, _, fs in os.walk(folder)
            for f in fs if f.lower().endswith(".rbproject")]
    if len(hits) != 1:
        raise RuntimeError("Verwachtte 1 .rbproject in het archief, vond er %d." % len(hits))
    return hits[0]


def _unzip(blob: bytes, dest: str):
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        z.extractall(dest)


def _rezip(folder: str) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for root, dirs, files in os.walk(folder):
            dirs.sort()
            files.sort()
            for f in files:
                full = os.path.join(root, f)
                z.write(full, os.path.relpath(full, folder).replace(os.sep, "/"))
    return buf.getvalue()


def open_project(path):
    """-> (sleutel, zip-bytes, dump-dict)"""
    key, blob = decrypt(open(path, "rb").read())
    tmp = tempfile.mkdtemp(prefix="zenix-")
    try:
        _unzip(blob, tmp)
        cfg = _find_cfg(tmp)
        out = os.path.join(tmp, "_dump.json")
        _java("dump", cfg, out)
        data = json.load(open(out, encoding="utf-8"))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return key, blob, data


def apply_edits(zip_bytes: bytes, key: bytes, edits) -> bytes:
    """edits: lijst '<naam>\\t<veld>\\t<waarde>' (+ @zone-regels)."""
    tmp = tempfile.mkdtemp(prefix="zenix-")
    try:
        _unzip(zip_bytes, tmp)
        cfg = _find_cfg(tmp)
        tsv = os.path.join(tmp, "_edits.tsv")
        with open(tsv, "w", encoding="utf-8") as f:
            f.write("\n".join(edits) + ("\n" if edits else ""))
        _java("apply", cfg, tsv)
        blob = _rezip(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return AESGCM(key).encrypt(key, blob, None)


# ---------------- Excel ----------------

def _hidden_sheet_data(zip_bytes: bytes, key: bytes):
    b64 = base64.b64encode(zip_bytes).decode("ascii")
    rows = [["ZENIX1"], [key_id(key)]]
    rows += [[b64[i:i + CHUNK]] for i in range(0, len(b64), CHUNK)]
    return rows


def project_to_xlsx(project_path: str, out_path: str, progress=None):
    from xlsx_build import rows_from_dump, write_rows
    from openpyxl import load_workbook

    if progress:
        progress("Project ontsleutelen…")
    key, blob, data = open_project(project_path)
    rows = rows_from_dump_obj(data)

    if progress:
        progress("Excel opbouwen…")
    write_rows(rows, out_path)

    wb = load_workbook(out_path)
    ws = wb.create_sheet(SHEET)
    for r, row in enumerate(_hidden_sheet_data(blob, key), start=1):
        ws.cell(row=r, column=1, value=row[0])
    ws.sheet_state = "hidden"
    wb.save(out_path)
    return {"project": data.get("project"), "elements": len(data["elements"]),
            "zones": len(data["zones"]), "rings": len(data["rings"]), "out": out_path}


def rows_from_dump_obj(data):
    """Zelfde indeling als de Google Sheet, maar uit een dump-dict."""
    from xlsx_build import rows_from_dump
    import json as _json
    fd, tmp = tempfile.mkstemp(suffix=".json")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            _json.dump(data, f, ensure_ascii=False)
        return rows_from_dump(tmp)
    finally:
        os.unlink(tmp)


def read_base(xlsx_path: str):
    from openpyxl import load_workbook
    wb = load_workbook(xlsx_path, data_only=True)
    if SHEET not in wb.sheetnames:
        raise RuntimeError("Dit Excel-bestand is niet door ZENiX gemaakt "
                           "(geen '%s'-tabblad)." % SHEET)
    ws = wb[SHEET]
    kid = str(ws.cell(row=2, column=1).value or "").strip()
    chunks = [str(ws.cell(row=r, column=1).value or "")
              for r in range(3, ws.max_row + 1)]
    blob = base64.b64decode("".join(chunks))
    return wb, kid, blob


def edits_from_xlsx(xlsx_path: str):
    """-> (edits, key, zip, telling)"""
    from diff_edits import diff_rows

    wb, kid, blob = read_base(xlsx_path)
    tmp = tempfile.mkdtemp(prefix="zenix-")
    try:
        _unzip(blob, tmp)
        cfg = _find_cfg(tmp)
        dump = os.path.join(tmp, "_base.json")
        _java("dump", cfg, dump)
        base = json.load(open(dump, encoding="utf-8"))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    key = next((k for k in load_keys() if key_id(k) == kid), None)
    if key is None:
        raise KeyError("De sleutel voor dit project (%s…) staat niet in keys.txt." % kid[:8])

    el_rows = [list(r) for r in wb["Elementen"].iter_rows(min_row=2, values_only=True)]
    zone_rows = [list(r) for r in wb["Zones"].iter_rows(min_row=2, values_only=True)]
    matrix = [list(r) for r in wb["Zone-lidmaatschap"].iter_rows(values_only=True)]

    base_zones = {str(z["id"]): z for z in base["zones"]}
    base_names = {z["name"]: str(z["id"]) for z in base["zones"]}

    edits, new_ids, next_id = [], {}, max([int(z) for z in base_zones] or [0]) + 1
    for row in zone_rows:
        if not row:
            continue
        zid = "" if row[0] is None else str(row[0]).strip()
        name = str(row[1] or "").strip()
        desc = str(row[2] or "").strip() if len(row) > 2 else ""
        if not zid:
            if name and name not in base_names and name not in new_ids:
                edits.append("@zone\tnew\t%s\t%s" % (name, desc))
                new_ids[name] = str(next_id)
                next_id += 1
            continue
        if zid in base_zones:
            z = base_zones[zid]
            if name != (z["name"] or "") or desc != (z.get("description") or ""):
                edits.append("@zone\t%s\t%s\t%s" % (zid, name, desc))

    el_lines, unknown = diff_rows(el_rows, base["elements"], skip_fields=("zones",))
    edits += el_lines

    if len(matrix) >= 3:
        name_to_id = dict(base_names)
        name_to_id.update(new_ids)
        head_ids, head_names = matrix[0], matrix[1]
        col_zone = {}
        for i in range(2, len(head_ids)):
            zid = str(head_ids[i]).strip() if head_ids[i] is not None else ""
            if not zid:
                zn = str(head_names[i]).strip() if i < len(head_names) and head_names[i] else ""
                zid = name_to_id.get(zn, "")
            if zid:
                col_zone[i] = zid
        for pos, row in enumerate(matrix[2:]):
            if pos >= len(el_rows):
                break
            orig = str(el_rows[pos][0] or "").strip()
            base_e = next((e for e in base["elements"] if e["name"] == orig), None)
            if base_e is None:
                continue
            chosen = sorted({zid for i, zid in col_zone.items()
                             if i < len(row) and str(row[i]).strip().upper()
                             in ("WAAR", "TRUE", "1", "JA", "YES", "X")},
                            key=lambda x: (len(x), x))
            current = sorted({str(z) for z in (base_e.get("zones") or [])},
                             key=lambda x: (len(x), x))
            if chosen != current:
                edits.append("%s\tzones\t%s" % (orig, ",".join(chosen)))

    return edits, key, blob, {"changes": len(edits), "unknown": unknown,
                              "project": base.get("project", "")}


def xlsx_to_project(xlsx_path: str, out_path: str, progress=None):
    if progress:
        progress("Excel lezen…")
    edits, key, blob, info = edits_from_xlsx(xlsx_path)
    if progress:
        progress("Project wegschrijven (%d wijzigingen)…" % len(edits))
    data = apply_edits(blob, key, edits)
    with open(out_path, "wb") as f:
        f.write(data)
    info["out"] = out_path
    return info


# ---------------- dongle / sleutels toevoegen ----------------

def keys_file():
    return os.path.join(EXE_DIR, "keys.txt")


def hasp_home():
    """Map met hasp-srm-api.jar + HASPJava_*.dll van de RingBus Tool-installatie."""
    for m in _module_dirs():
        if os.path.exists(os.path.join(m, "ext", "hasp-srm-api.jar")):
            return m
    return None


def read_dongle(project_path=None):
    """Lees de sleutel(s) uit de HASP-dongle. Geeft een lijst hex-strings."""
    modules = hasp_home()
    if not modules:
        raise RuntimeError("RingBus Tool niet gevonden (nodig voor de dongle-driver).")
    lib = os.path.join(modules, "lib")
    hasp_jar = os.path.join(modules, "ext", "hasp-srm-api.jar")
    sep = ";" if os.name == "nt" else ":"
    cp = sep.join([res("app", "build"), hasp_jar])
    cmd = [java_exe(), "-Djava.library.path=" + lib, "-cp", cp, "ZenixKey"]
    if project_path:
        cmd.append(project_path)
    p = subprocess.run(cmd, capture_output=True, text=True, errors="replace")
    out = (p.stdout or "") + (p.stderr or "")
    keys = [l.split("=", 1)[1].strip() for l in out.splitlines() if l.startswith("KEY=")]
    if not keys:
        err = next((l.split("=", 1)[1] for l in out.splitlines() if l.startswith("ERROR=")), "")
        raise RuntimeError(err or "Geen sleutel gevonden. Dongle aangesloten? RingBus Tool afgesloten?")
    return keys


def add_keys(hex_keys):
    """Voeg sleutels toe aan keys.txt (dedupe) en geef het pad terug."""
    path = keys_file()
    have = {k.hex() for k in load_keys()}
    new = []
    for h in hex_keys:
        h = h.replace("KEY=", "").replace(" ", "").replace(":", "").strip().lower()
        try:
            b = bytes.fromhex(h)
        except ValueError:
            raise RuntimeError("Ongeldige hex-sleutel: %s…" % h[:12])
        if len(b) != 32:
            raise RuntimeError("Een sleutel is 64 hex-tekens (32 bytes), deze is %d." % len(b))
        if b.hex() not in have:
            new.append(b.hex())
            have.add(b.hex())
    if new:
        first = not os.path.exists(path)
        with open(path, "a", encoding="utf-8") as f:
            if first:
                f.write("# ZENiX Bridge - projectsleutels (een per lijn)\n")
            for k in new:
                f.write(k + "\n")
    return path, len(new)


def java_check():
    """Controleer of de gebundelde JRE de classes kan laden (geen versiemismatch)."""
    try:
        p = subprocess.run([java_exe(), "-cp", classpath(), "ZenixTool"],
                           capture_output=True, text=True, errors="replace")
    except Exception as e:
        return False, str(e)
    out = (p.stdout or "") + (p.stderr or "")
    if "UnsupportedClassVersionError" in out:
        return False, "JRE te oud voor de meegeleverde classes"
    if "NoClassDefFoundError" in out or "ClassNotFoundException" in out:
        return False, out.strip().splitlines()[-1]
    return True, "ok"
