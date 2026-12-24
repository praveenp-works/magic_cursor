"""v80 code end to end: an older install (same new code labelled 79) is updated to the
v80 candidate by CLICKING the real gear-menu "Check for updates" button."""
import json, os, re, sys, time, shutil
import pyautogui
from common import *

pyautogui.FAILSAFE = False
OLD, NEW, REAL79 = sys.argv[1], sys.argv[2], sys.argv[3]
SHAS[sha(OLD)] = "v79test(new code)"
SHAS[sha(NEW)] = "v80"
SHAS[sha(REAL79)] = "real-v79"
API = "https://api.github.com/repos/praveenp-works/magic_cursor/releases/tags/test-v80"
ENV = {"MAGIC_CURSOR_TEST": "1", "MAGIC_CURSOR_RELEASE_API": API,
       "GEMINI_API_KEY": "AQ.test-key-for-update-test-only-000000000000"}
R = {"checks": {}}
keeper = LogKeeper("new")


def check(name, ok, detail=""):
    R["checks"][name] = {"ok": bool(ok), "detail": detail}
    print(("PASS " if ok else "FAIL ") + name, detail)


def pos(name, after):
    def f():
        t = keeper.poll()[after:]
        m = re.findall(r"TESTPOS %s (-?\d+) (-?\d+)" % name, t)
        return (int(m[-1][0]), int(m[-1][1])) if m else None
    return wait_for(f, 25, 0.5)


def open_settings(tag):
    sw, sh = pyautogui.size()
    for attempt in range(3):
        mark = len(keeper.poll())
        if attempt == 0:
            pyautogui.hotkey("ctrl", "shift", "space")
        else:
            w = pos("widget", 0)
            print("widget at", w)
            if w:
                pyautogui.click(*w)
        time.sleep(3)
        pyautogui.click(sw // 2, sh // 2)          # a click picks the whole screen
        g = pos("gear", mark)
        if g:
            time.sleep(1.5)
            snap(tag + "_panel")
            mark = len(keeper.poll())
            pyautogui.click(*g)
            u = pos("update", mark)
            if u:
                time.sleep(1)
                snap(tag + "_settings")
                return u
        pyautogui.press("esc")
        time.sleep(2)
    return None


reset_state({"theme": "dark", "read_aloud": False, "autostart": True, "widget": True, "voice_off": True})
dl = os.path.join(DL, "MagicCursor.exe")
shutil.copy(OLD, dl)
start(dl, ENV)
ok = wait_for(lambda: "Magic Pointer is running" in keeper.poll(), 180, keeper=keeper)
check("old build starts", ok)
time.sleep(5)
R["before"] = state("before")
check("installed copy is the old build", R["before"]["installed_exe"] == "v79test(new code)" and R["before"]["version_txt"] == "79")

u = open_settings("1")
check("gear menu opened, update button found", u, str(u))
mark = len(keeper.poll())
t0 = time.time()
pyautogui.click(*u)
got = wait_for(lambda: re.search(r"Update status: Downloading version 80\u2026 [1-9]\d?%", keeper.poll()[mark:]), 120, 0.3)
time.sleep(0.5)
snap("2_downloading")
check("progress shown while downloading", got, got.group(0) if got else "")
inst = wait_for(lambda: "Update status: Installing version 80" in keeper.poll()[mark:], 300, 0.3)
snap("3_installing")
check("installing message shown", inst)
done = wait_for(lambda: "Updated from version 79 to 80" in keeper.poll(), 240, 0.5, keeper)
dt = time.time() - t0
check("new version started after the click", done, "%.0f s after click" % dt)
time.sleep(3.5)
snap("4_after_restart_toast")
time.sleep(15)
R["after"] = st = state("after")
running = st["running"]
check("only v80 runs, from the installed path", running and all(r.startswith("v80 @ ") and r.endswith("MagicPointer\\MagicCursor.exe") for r in running), str(running))
check("installed exe replaced by v80", st["installed_exe"] == "v80")
check("version.txt = 80", st["version_txt"] == "80")
check("start-with-Windows still points to the installed exe", (st["run_key"] or "").strip('"').lower() == INSTEXE.lower(), st["run_key"])
check("settings kept (dark theme etc.)", json.loads(st["settings"]).get("theme") == "dark", st["settings"])
same = wait_for(lambda: label(dl) == "v80", 60, 2)
check("the Downloads copy the user opened was also updated to v80", same, label(dl))
check("downloaded update file tidied", not any(n.startswith("MagicCursor_update_") for n in st["install_dir"]), str(st["install_dir"]))
R["zone_identifier_installed"] = zone_id(INSTEXE)
check("Windows 'downloaded from internet' mark absent on installed exe", zone_id(INSTEXE) is None)

# up to date
u = open_settings("5")
mark = len(keeper.poll())
if u:
    pyautogui.click(*u)
up = wait_for(lambda: "Update status: Up to date (version 80)" in keeper.poll()[mark:], 90, 0.5)
time.sleep(1)
snap("5_up_to_date")
check("v80 says Up to date when clicked again", up)
pyautogui.press("esc")
time.sleep(2)

# an OLD copy (real v79) is opened by hand from the Desktop while v80 runs
desk = os.path.join(HOME, "Desktop")
os.makedirs(desk, exist_ok=True)
old_copy = os.path.join(desk, "MagicCursor.exe")
shutil.copy(REAL79, old_copy)
start(old_copy, ENV)
time.sleep(60)
keeper.poll()
st2 = state("after_opening_old_copy")
check("opening an old v79 copy doesn't replace the running v80", st2["running"] and all(r.startswith("v80 @ ") for r in st2["running"]), str(st2["running"]))
check("that old Desktop copy was turned into v80", label(old_copy) == "v80", label(old_copy))

# error path: a test channel that doesn't exist
kill_all()
keeper.save(keeper.poll())
start(INSTEXE, dict(ENV, MAGIC_CURSOR_RELEASE_API=API.replace("test-v80", "no-such-release")))
keeper.prev = ""
wait_for(lambda: "Magic Pointer is running" in logtext(), 180)
time.sleep(3)
u = open_settings("6")
mark = len(keeper.poll())
if u:
    pyautogui.click(*u)
err = wait_for(lambda: re.search(r"Update status: Couldn't update: .*", keeper.poll()[mark:]), 90, 0.5)
dp = pos("download_page", mark)
time.sleep(1)
snap("6_error_with_download_button")
check("error shows a reason and an Open download page button", err and dp, (err.group(0) if err else "") + " button=%s" % (dp,))
kill_all()
keeper.save(keeper.poll())
R["passed"] = all(c["ok"] for c in R["checks"].values())
json.dump(R, open(os.path.join(OUT, "new_flow_results.json"), "w"), indent=1)
print("RESULT", "PASS" if R["passed"] else "FAIL")
sys.exit(0 if R["passed"] else 1)
