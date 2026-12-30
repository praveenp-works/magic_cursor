"""v81 smoke test on a real Windows runner: a fresh PC with NO Gemini key starts Magic Cursor,
asks a question, and Yathin AI answers (screenshots in evidence/)."""
import json, os, sys, time
import pyautogui
from common import *

pyautogui.FAILSAFE = False
EXE = sys.argv[1]
SHAS[sha(EXE)] = "candidate"
for k in ("GEMINI_API_KEY", "GOOGLE_API_KEY"):
    os.environ.pop(k, None)
try:
    os.remove(os.path.join(HOME, ".magic_pointer_key"))
except Exception:
    pass
keeper, fails = LogKeeper("yai"), []


def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name, detail)
    if not ok:
        fails.append(name)


def pos(name, after, t=25):
    def f():
        m = re.findall(r"TESTPOS %s (-?\d+) (-?\d+)" % name, keeper.poll()[after:])
        return (int(m[-1][0]), int(m[-1][1])) if m else None
    return wait_for(f, t, 0.5)


reset_state({"theme": "light", "read_aloud": False, "autostart": False, "widget": True, "voice_off": True})
start(EXE, {"MAGIC_CURSOR_TEST": "1"})
check("starts with no Gemini key (no key prompt)", wait_for(lambda: "Magic Pointer is running" in keeper.poll(), 180, keeper=keeper))
time.sleep(5)
sw, sh = pyautogui.size()


def open_panel():
    for attempt in range(3):
        mark = len(keeper.poll())
        if attempt == 0:
            pyautogui.hotkey("ctrl", "shift", "space")
        else:
            ws = [(int(a), int(b)) for a, b in re.findall(r"TESTPOS widget (-?\d+) (-?\d+)", keeper.poll())]
            ws = [p for p in ws if p[0] > 60 or p[1] > 60] or ws   # a rebuilt widget first reports (23, 23)
            w = ws[-1] if ws else None
            print("widget at", w)
            if w:
                pyautogui.click(*w)
        time.sleep(3)
        pyautogui.click(sw // 2, sh // 2)          # a click picks the whole screen
        g = pos("gear", mark)
        if g:
            return g
        pyautogui.press("esc")
        time.sleep(2)


gear = open_panel()
check("panel opened", gear, str(gear))
time.sleep(2)
snap("1_panel")
pyautogui.write("What is 12 times 12? Reply with just the number.", interval=0.03)
pyautogui.press("enter")
for i, w in enumerate((8, 15, 25)):
    time.sleep(w)
    snap("2_answer_%d" % i)
log = keeper.poll()
check("no Yathin AI connection error", "Yathin AI unreachable" not in log, log[-800:])
check("no crash in log", "Traceback" not in log, log[-800:])


def engine():
    try:
        return json.load(open(SETTINGS)).get("engine", "yathin")
    except Exception:
        return "?"


def click_pos(name, mark, t=20):
    p = pos(name, mark, t)
    check("found " + name, p, str(p))
    if p:
        pyautogui.click(*p)
    time.sleep(2.5)
    return p


# v83: the AI picker in the header (Yathin AI | Gemini), in a fresh panel so the positions are current.
# Each mark is taken BEFORE the click that makes the app report new positions.
pyautogui.press("esc")
time.sleep(3)
mark = len(keeper.poll())
open_panel()
time.sleep(1.5)
m1 = len(keeper.poll())
click_pos("picker", mark)
snap("4_picker_open")
m2 = len(keeper.poll())
click_pos("pick_gemini", m1)                   # no key yet: asks for it inline
snap("5_gemini_asks_key")
m3 = len(keeper.poll())
if click_pos("keyentry", m2):
    pyautogui.write("AIzaSmokeTestNotARealKey", interval=0.02)
    pyautogui.press("enter")
    time.sleep(3)
check("Gemini picked and remembered", engine() == "gemini", engine())
snap("6_gemini_header")
m4 = len(keeper.poll())
click_pos("picker", m3)
snap("7_picker_gemini_on")
click_pos("pick_yathin", m4)
check("Yathin AI picked again", engine() == "yathin", engine())
snap("8_yathin_header")
log = keeper.poll()
check("no crash after picking", "Traceback" not in log, log[-800:])


def gemini_chat(tag, q):
    """v84: chat with Gemini picked; the app must stay open and ask for a key (inline) instead of crashing."""
    pyautogui.press("esc")
    time.sleep(3)
    mark = len(keeper.poll())
    g = open_panel()
    check(tag + ": panel opened", g, str(g))
    time.sleep(1.5)
    mark = len(keeper.poll())
    pyautogui.write(q, interval=0.03)
    pyautogui.press("enter")
    time.sleep(12)
    snap("9_" + tag)
    check(tag + ": key prompt shown", pos("keyentry", mark, 30), "")
    check(tag + ": still running", procs(), str(running_versions()))
    log = keeper.poll()[mark:]
    check(tag + ": no crash in log", "Traceback" not in log, log[-800:])


# Gemini with a bad key (the fake one saved above): friendly error + key prompt, still running.
mark = len(keeper.poll())
pyautogui.press("esc")
time.sleep(3)
open_panel()
time.sleep(1.5)
m1 = len(keeper.poll())
click_pos("picker", mark)
click_pos("pick_gemini", m1)
check("Gemini picked (saved key)", engine() == "gemini", engine())
gemini_chat("gemini_bad_key", "What is 3 plus 4?")
# Gemini picked but no key at all: the key prompt, still running.
try:
    os.remove(os.path.join(HOME, ".magic_pointer_key"))
except Exception as ex:
    print("remove key:", ex)
gemini_chat("gemini_no_key", "What is 5 plus 6?")
pyautogui.press("esc")                         # close; open a fresh panel for the gear menu
time.sleep(3)
gear2 = open_panel()
if gear2:
    time.sleep(1.5)
    mark = len(keeper.poll())
    pyautogui.click(*gear2)
    check("gear menu opened", pos("update", mark), "")
    time.sleep(1.5)
snap("3_settings")
check("still running", procs(), str(running_versions()))
keeper.save()
kill_all()
sys.exit(1 if fails else 0)
