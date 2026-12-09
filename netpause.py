#!/usr/bin/env python3
"""NET//PAUSE backend: freeze your background downloads and uploads with one click, thaw them with another.

  python3 netpause.py status   -> one JSON line for the widget
  python3 netpause.py pause    -> write the pause flag, freeze matching processes, hold idle launchd jobs
  python3 netpause.py resume   -> thaw, reload the held launchd jobs, remove the flag
  python3 netpause.py toggle

How a pause works (nothing is killed, so every transfer picks up where it stopped):
  1. The FLAG file is written. Your own scripts can check it and skip network work while it exists.
  2. Every process whose command line matches a pattern in "processes" (and all its children) gets SIGSTOP.
     Frozen processes send nothing; SIGCONT on resume lets them carry on mid-transfer (yt-dlp, rclone and
     browsers retry a dropped connection by themselves).
  3. Each launchd agent in "launchd" that is idle right now is booted out, so its timer can't start a new run.
     A job that is running is frozen instead (launchd never starts a second copy of a running job).
  Resume reverses all three. Configured agents that are not loaded but have a plist in ~/Library/LaunchAgents
  are bootstrapped again, so a pause done by hand is undone too.

Config: ~/Library/Application Support/STUDYTERM/netpause/config.json (created on first run). Stdlib only.
"""
import json, os, re, signal, subprocess, sys, time
from pathlib import Path

HOME = Path.home()
DIR = HOME / "Library/Application Support/STUDYTERM/netpause"
CFG_PATH, STATE = DIR / "config.json", DIR / "state.json"
DEFAULT = {
    "flag": str(DIR / "PAUSED"),
    "processes": ["(^|/)yt-dlp( |$)", "(^|/)youtube-dl( |$)", "(^|/)gallery-dl( |$)", "(^|/)aria2c( |$)", "(^|/)rclone( |$)"],
    "launchd": [],
    "auto_resume_hours": 0,
}


def cfg():
    DIR.mkdir(parents=True, exist_ok=True)
    if not CFG_PATH.exists():
        CFG_PATH.write_text(json.dumps(DEFAULT, indent=2) + "\n")
    try:
        c = {**DEFAULT, **json.loads(CFG_PATH.read_text())}
    except Exception:
        c = dict(DEFAULT)
    c["flag"] = Path(os.path.expanduser(c["flag"]))
    return c


def write(p, text):
    p = Path(p); p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(p.name + ".tmp"); tmp.write_text(text); os.replace(tmp, p)


def load_state():
    try: return json.loads(STATE.read_text())
    except Exception: return {}


def procs():
    """[(pid, ppid, stat, args)] for this user's processes."""
    out = subprocess.run(["ps", "-U", str(os.getuid()), "-o", "pid=,ppid=,stat=,args="], capture_output=True, text=True).stdout
    rows = []
    for line in out.splitlines():
        parts = line.strip().split(None, 3)
        if len(parts) == 4 and parts[0].isdigit():
            rows.append((int(parts[0]), int(parts[1]), parts[2], parts[3]))
    return rows


def matches(c, rows=None):
    """pids matching a pattern, plus all their descendants. Never this script or its parents."""
    rows = rows if rows is not None else procs()
    me = {os.getpid(), os.getppid()}
    pats = [re.compile(p) for p in c["processes"]]
    hit = {pid for pid, _, _, a in rows if pid not in me and "netpause.py" not in a and any(p.search(a) for p in pats)}
    kids = {}
    for pid, ppid, _, _ in rows: kids.setdefault(ppid, []).append(pid)
    todo = list(hit)
    while todo:
        for k in kids.get(todo.pop(), []):
            if k not in hit and k not in me: hit.add(k); todo.append(k)
    return hit


def signal_all(pids, sig):
    n = 0
    for pid in pids:
        try: os.kill(pid, sig); n += 1
        except (ProcessLookupError, PermissionError): pass
    return n


def lctl(*a):
    return subprocess.run(["launchctl", *a], capture_output=True, text=True)


def job(label):
    """'running' | 'idle' | 'unloaded'"""
    r = lctl("print", f"gui/{os.getuid()}/{label}")
    if r.returncode != 0: return "unloaded"
    return "running" if re.search(r"^\s*pid = \d+", r.stdout, re.M) else "idle"


def pause(c):
    st = load_state()
    if c["flag"].is_file() and st.get("paused"):
        return "already paused"
    since = int(time.time())
    write(c["flag"], json.dumps({"paused": True, "since": since, "by": "netpause"}) + "\n")
    held = []
    for label in c["launchd"]:
        if job(label) == "idle" and lctl("bootout", f"gui/{os.getuid()}/{label}").returncode == 0:
            held.append(label)
    frozen = sorted(matches(c))
    n = signal_all(frozen, signal.SIGSTOP)
    write(STATE, json.dumps({"paused": True, "since": since, "frozen": frozen, "held": held}))
    return f"froze {n} process{'es' if n != 1 else ''} · held {len(held)} job{'s' if len(held) != 1 else ''}"


def resume(c):
    st = load_state()
    pids = set(st.get("frozen", [])) | matches(c)   # also thaw anything that matched later
    n = signal_all(sorted(pids), signal.SIGCONT)
    back = 0
    for label in dict.fromkeys(st.get("held", []) + list(c["launchd"])):
        plist = HOME / "Library/LaunchAgents" / f"{label}.plist"
        if job(label) == "unloaded" and plist.exists():
            if lctl("bootstrap", f"gui/{os.getuid()}", str(plist)).returncode == 0: back += 1
    try: c["flag"].unlink()
    except FileNotFoundError: pass
    write(STATE, json.dumps({"paused": False, "resumed": int(time.time()), "last_pause_s": int(time.time()) - st.get("since", int(time.time()))}))
    return f"thawed {n} · reloaded {back} job{'s' if back != 1 else ''}"


def status(c):
    st = load_state()
    paused = c["flag"].is_file()
    rows = procs()
    m = matches(c, rows)
    stopped = {pid for pid, _, s, _ in rows if "T" in s}
    since = st.get("since") if paused else None
    if paused and not since:   # flag written by someone else (a script or by hand)
        try: since = int(json.loads(c["flag"].read_text()).get("since") or c["flag"].stat().st_mtime)
        except Exception: since = int(c["flag"].stat().st_mtime)
    h = float(c.get("auto_resume_hours") or 0)
    if paused and h > 0 and since and time.time() - since > h * 3600:
        return {"paused": False, "msg": "auto-resumed: " + resume(c), "active": len(m), "frozen": 0}
    return {"paused": paused, "since": since, "active": len(m - stopped), "frozen": len(m & stopped),
            "jobs": len(c["launchd"]), "held": len(st.get("held", [])) if paused else 0}


def main():
    c = cfg()
    cmd = sys.argv[1] if len(sys.argv) > 1 else "status"
    if cmd == "toggle": cmd = "resume" if c["flag"].is_file() else "pause"
    if cmd == "pause": out = {"msg": pause(c)}
    elif cmd == "resume": out = {"msg": resume(c)}
    elif cmd == "status": out = status(c)
    else: sys.exit("usage: netpause.py status|pause|resume|toggle")
    if cmd != "status":
        st = load_state(); st.update(msg=out["msg"], msg_t=int(time.time())); write(STATE, json.dumps(st))
    else:
        st = load_state()
        if st.get("msg") and time.time() - st.get("msg_t", 0) < 6: out.setdefault("msg", st["msg"])
    print(json.dumps(out))


if __name__ == "__main__":
    main()
