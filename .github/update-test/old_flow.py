"""A real released old .exe (v78 or v79) updating itself the way users' PCs do it.
argv: old_exe target_label target_exe use_proxy(0/1) tag"""
import json, os, sys, time, shutil
from common import *

OLD, TARGET_LABEL, TARGET, PROXY, TAG = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4] == "1", sys.argv[5]
SHAS[sha(OLD)] = TAG
SHAS[sha(TARGET)] = TARGET_LABEL
for extra in sys.argv[6:]:
    l, p = extra.split("=", 1)
    SHAS.setdefault(sha(p), l)
ENV = {"GEMINI_API_KEY": "AQ.test-key-for-update-test-only-000000000000"}
if PROXY:
    ENV.update(HTTPS_PROXY="http://127.0.0.1:8080", HTTP_PROXY="http://127.0.0.1:8080")
R = {"old": TAG, "target": TARGET_LABEL, "checks": {}, "timeline": []}
keeper = LogKeeper(TAG + "_to_" + TARGET_LABEL)


def check(name, ok, detail=""):
    R["checks"][name] = {"ok": bool(ok), "detail": detail}
    print(("PASS " if ok else "FAIL ") + name, detail)


if PROXY:   # local proxy that answers "releases/latest" with the test-v80 pre-release
    import socket, subprocess
    mitm = os.path.join(os.path.dirname(sys.executable), "Scripts", "mitmdump.exe")
    subprocess.Popen([mitm, "-s", os.path.abspath("redirect_latest.py"), "--listen-port", "8080"],
                     stdout=open(os.path.join(OUT, "mitm.log"), "w"), stderr=subprocess.STDOUT)
    def up():
        try:
            socket.create_connection(("127.0.0.1", 8080), 1).close()
            return True
        except OSError:
            return False
    print("proxy up:", wait_for(up, 60, 1))
reset_state({"theme": "dark", "read_aloud": False, "autostart": True, "widget": True, "voice_off": True})
dl = os.path.join(DL, "MagicCursor.exe")
shutil.copy(OLD, dl)
start(dl, ENV)
t0 = time.time()
# old versions check by themselves 30 s after starting (same code as the button)
def updated():
    keeper.poll()
    r = running_versions()
    R["timeline"].append([round(time.time() - t0), r])
    return r and all(x.startswith(TARGET_LABEL + " @") for x in r) and label(INSTEXE) == TARGET_LABEL
ok = wait_for(updated, 420, 3, keeper)
time.sleep(20)
keeper.poll()
st = state("after_update")
R["after_update"] = st
check("old %s updated itself to %s and it is running" % (TAG, TARGET_LABEL),
      st["running"] and all(x.startswith(TARGET_LABEL + " @") for x in st["running"]), str(st["running"]))
check("installed copy is %s" % TARGET_LABEL, st["installed_exe"] == TARGET_LABEL, str(st["installed_exe"]))
snap(TAG + "_to_" + TARGET_LABEL + "_after_update")

# Windows restart: the Run entry starts the installed copy
kill_all()
keeper.save(keeper.poll()); keeper.prev = ""
cmd = (st["run_key"] or "").strip('"')
if cmd and os.path.exists(cmd):
    start(cmd, ENV)
    time.sleep(45)
st2 = state("after_reboot")
R["after_reboot"] = st2
check("after a Windows restart %s runs" % TARGET_LABEL,
      st2["running"] and all(x.startswith(TARGET_LABEL + " @") for x in st2["running"]), str(st2["running"]))

# the user opens the file they first downloaded (still the old version in Downloads)
start(dl, ENV)
time.sleep(70)
keeper.poll()
st3 = state("after_reopening_download")
R["after_reopening_download"] = st3
R["downloads_copy_now"] = label(dl)
check("opening the old Downloads file keeps %s running" % TARGET_LABEL,
      st3["running"] and all(x.startswith(TARGET_LABEL + " @") for x in st3["running"]), str(st3["running"]))
kill_all()
keeper.save(keeper.poll())
R["passed"] = all(c["ok"] for c in R["checks"].values())
json.dump(R, open(os.path.join(OUT, "old_%s_to_%s.json" % (TAG, TARGET_LABEL)), "w"), indent=1)
print("RESULT", "PASS" if R["passed"] else "FAIL")
