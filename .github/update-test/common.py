"""Shared helpers for the Magic Cursor Windows update tests (GitHub Actions windows runner)."""
import hashlib, json, os, re, shutil, subprocess, time, winreg
import mss, mss.tools

HOME = os.path.expanduser("~")
LOG = os.path.join(HOME, "magic_pointer_log.txt")
SETTINGS = os.path.join(HOME, ".magic_pointer_settings.json")
INST = os.path.join(os.environ["LOCALAPPDATA"], "MagicPointer")
INSTEXE = os.path.join(INST, "MagicCursor.exe")
DL = os.path.join(HOME, "Downloads")
OUT = os.path.abspath("evidence")
os.makedirs(OUT, exist_ok=True)
os.makedirs(DL, exist_ok=True)
SHAS = {}            # sha256 -> label, filled by the test


def sha(p):
    try:
        with open(p, "rb") as f:
            return hashlib.sha256(f.read()).hexdigest()
    except Exception as ex:
        return "ERR:%s" % ex


def label(p):
    return SHAS.get(sha(p), "unknown(%s)" % sha(p)[:12])


def snap(name):
    with mss.mss() as m:
        img = m.grab(m.monitors[1])
        mss.tools.to_png(img.rgb, img.size, output=os.path.join(OUT, name + ".png"))
    print("[snap]", name)


def logtext():
    try:
        with open(LOG, encoding="utf-8", errors="replace") as f:
            return f.read()
    except Exception:
        return ""


class LogKeeper:
    """The app rewrites its log on a fresh start: keep every version we saw."""
    def __init__(self, tag):
        self.tag, self.prev, self.n = tag, "", 0

    def poll(self):
        t = logtext()
        if self.prev and not t.startswith(self.prev[:200]):
            self.save(self.prev)
        self.prev = t
        return t

    def save(self, t=None):
        self.n += 1
        with open(os.path.join(OUT, "%s_log_%d.txt" % (self.tag, self.n)), "w", encoding="utf-8") as f:
            f.write(self.prev if t is None else t)


def wait_for(cond, timeout, step=1.0, keeper=None):
    end = time.time() + timeout
    while time.time() < end:
        if keeper:
            keeper.poll()
        r = cond()
        if r:
            return r
        time.sleep(step)
    return None


def procs():
    ps = ("Get-CimInstance Win32_Process | Where-Object { $_.Name -like 'MagicCursor*' } | "
          "Select-Object ProcessId,ParentProcessId,ExecutablePath,CommandLine | ConvertTo-Json -Compress")
    out = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True).stdout.strip()
    if not out:
        return []
    d = json.loads(out)
    return d if isinstance(d, list) else [d]


def running_versions():
    return sorted({label(p["ExecutablePath"]) + " @ " + p["ExecutablePath"] for p in procs() if p.get("ExecutablePath")})


def kill_all():
    subprocess.run(["taskkill", "/F", "/IM", "MagicCursor*"], capture_output=True)
    subprocess.run(["powershell", "-NoProfile", "-Command",
                    "Get-Process | Where-Object { $_.ProcessName -like 'MagicCursor*' } | Stop-Process -Force"],
                   capture_output=True)
    time.sleep(3)


def reset_state(settings):
    kill_all()
    shutil.rmtree(INST, ignore_errors=True)
    for p in (LOG,):
        try:
            os.remove(p)
        except Exception:
            pass
    # a real PC always has the Run key; a fresh CI runner may not
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run", 0,
                            winreg.KEY_SET_VALUE) as k:
        try:
            winreg.DeleteValue(k, "Magic Pointer")
        except Exception:
            pass
    with open(SETTINGS, "w") as f:
        json.dump(settings, f)


def run_key():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run") as k:
            return winreg.QueryValueEx(k, "Magic Pointer")[0]
    except Exception:
        return None


def read(p):
    try:
        with open(p) as f:
            return f.read().strip()
    except Exception:
        return None


def zone_id(p):
    try:
        with open(p + ":Zone.Identifier") as f:
            return f.read().strip()
    except Exception:
        return None


def start(exe, env_extra=None, args=()):
    env = dict(os.environ)
    env.update(env_extra or {})
    return subprocess.Popen([exe] + list(args), env=env, cwd=os.path.dirname(exe))


def state(tag):
    s = {"running": running_versions(), "installed_exe": label(INSTEXE) if os.path.exists(INSTEXE) else None,
         "version_txt": read(os.path.join(INST, "version.txt")), "running_txt": read(os.path.join(INST, "running.txt")),
         "run_key": run_key(), "install_dir": sorted(os.listdir(INST)) if os.path.isdir(INST) else [],
         "settings": read(SETTINGS)}
    print("[state %s]" % tag, json.dumps(s, indent=1))
    return s
