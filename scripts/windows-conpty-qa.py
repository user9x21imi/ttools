"""Bounded installed ttools smoke/latency check through an owned ConPTY."""
import argparse, json, os, queue, tempfile, re, subprocess, threading, time
from pathlib import Path
import psutil
from winpty import PtyProcess

ANSI = re.compile(r"\x1b(?:\[[0-?]*[ -/]*[@-~]|\][^\x07]*(?:\x07|\x1b\\))")
ROOT = Path(os.environ.get("TTOOLS_QA_OUT", "artifacts/conpty-qa"))

def run_once(index, *, offline_demo=False, profile=None):
    out = []
    q = queue.Queue()
    env = os.environ.copy()
    env["TTOOLS_AUTOUPDATE"] = "0"
    if profile is not None:
        env.update({f"TSPOTIFY_{kind.upper()}_DIR": str(Path(profile) / kind) for kind in ("data", "cache", "config")})
    command = "cmd.exe /d /c ttools --app tspotify --demo" if offline_demo else "cmd.exe /d /c ttools"
    p = PtyProcess.spawn(command, dimensions=(42, 140), env=env)
    started = time.perf_counter()
    first = None
    post_enter_first = None
    first_player = None
    peak_rss = 0
    cpu_samples = []
    frames = []
    stop = threading.Event()
    def reader():
        while not stop.is_set():
            try:
                chunk = p.read(4096)
                if chunk:
                    q.put((time.perf_counter(), chunk))
                elif not p.isalive():
                    break
            except (EOFError, OSError):
                break
    t = threading.Thread(target=reader, daemon=True); t.start()
    def tree_cpu():
        try:
            root = psutil.Process(p.pid)
            procs = [root] + root.children(recursive=True)
            return sum(x.cpu_times().user + x.cpu_times().system for x in procs if x.is_running())
        except (psutil.Error, OSError):
            return 0.0
    try:
        root = psutil.Process(p.pid)
        for x in [root] + root.children(recursive=True): x.cpu_percent(None)
    except (psutil.Error, OSError): pass
    def drain(seconds, after_enter=False):
        nonlocal first, post_enter_first, first_player, peak_rss
        end = time.perf_counter() + seconds
        while time.perf_counter() < end:
            try: stamp, chunk = q.get(timeout=0.05)
            except queue.Empty: continue
            if first is None: first = stamp
            if after_enter and post_enter_first is None: post_enter_first = stamp
            clean = ANSI.sub("", chunk).replace("\r", "")
            previous = frames[-1]["text"][-32:] if frames else ""
            if after_enter and first_player is None and any(marker in previous + clean for marker in ("NOW PLAYING", "PLAYER MODE", "ПЛЕЕР")):
                first_player = stamp
            out.append(chunk)
            frames.append({"t": round(stamp - started, 3), "text": clean[-500:]})
            try:
                root = psutil.Process(p.pid)
                procs = [root] + root.children(recursive=True)
                rss = sum(x.memory_info().rss for x in procs if x.is_running())
                peak_rss = max(peak_rss, rss)
                cpu_samples.append(sum(x.cpu_percent(None) for x in procs if x.is_running()))
            except (psutil.Error, OSError): pass
    drain(1.5, after_enter=offline_demo)
    before_enter = started if offline_demo else time.perf_counter()
    cpu_start = tree_cpu()
    if not offline_demo:
        p.write("\r\n")
    drain(7.0, after_enter=True)
    # Exercise the installed TUI without relying on a GUI window: F1 help,
    # rapid transport input, resize, and reversible Player Mode transition.
    p.write("\x1bOP")
    drain(0.45, after_enter=True)
    p.write("nn  ")
    drain(0.45, after_enter=True)
    p.setwinsize(32, 110)
    drain(0.45, after_enter=True)
    p.write("\x1bOR")
    drain(0.55, after_enter=True)
    p.write("\x1bOR")
    drain(0.55, after_enter=True)
    p.setwinsize(42, 140)
    drain(0.45, after_enter=True)
    cpu_end = tree_cpu()
    cpu_wall = max(0.001, time.perf_counter() - before_enter)
    response = ANSI.sub("", "".join(out)).replace("\r", "")
    p.write("\x11")
    drain(1.0)
    stop.set()
    try: p.close(force=True)
    except Exception: pass
    elapsed = time.perf_counter() - started
    oauth_seen = "accounts.spotify.com/authorize" in response
    return {
        "run": index,
        "offline_demo": offline_demo,
        "oauth_url_seen": oauth_seen,
        "first_output_s": round(first - started, 3) if first is not None else None,
        "entry_to_first_output_s": round(post_enter_first - before_enter, 3) if post_enter_first is not None else None,
        "entry_to_player_frame_s": round(first_player - before_enter, 3) if first_player is not None else None,
        "peak_rss_mb": round(peak_rss / 1024 / 1024, 1),
        "cpu_percent_tree_delta": round(max(0.0, cpu_end - cpu_start) / cpu_wall * 100, 1),
        "help_seen": any("HELP" in f["text"] or "ПОМОЩ" in f["text"] for f in frames),
        "resize_frames": sum("RESIZE" in f["text"] or "PLAYER" in f["text"] for f in frames),
        "player_mode_seen": first_player is not None and not oauth_seen,
        "frames": [{"t": f["t"], "chars": len(f["text"])} for f in frames[-40:]],
        "elapsed_s": round(elapsed, 3),
        "launcher_seen": "ПРИЛОЖЕНИЯ" in response or "APPLICATION" in response,
        "spotify_seen": "tspotify" in response.lower() or "spotify" in response.lower(),
        "demo_track_seen": "Night Drive" in response or "Ghosts on Tape" in response,
    }

def main():
    ROOT.mkdir(parents=True, exist_ok=True)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--offline-demo", action="store_true", help="no-account rendering check, not launcher, Windows Terminal, or playback acceptance")
    parser.add_argument("--runs", type=int, choices=range(1, 4), default=3)
    args = parser.parse_args()
    rows = []
    for i in range(1, args.runs + 1):
        if args.offline_demo:
            with tempfile.TemporaryDirectory(prefix="ttools-offline-qa-") as profile:
                rows.append(run_once(i, offline_demo=True, profile=profile))
        else:
            rows.append(run_once(i))
    payload = {"command": "ttools --app tspotify --demo" if args.offline_demo else "ttools", "selection": None if args.offline_demo else "Enter", "host": "ConPTY", "runs": rows}
    path = ROOT / (time.strftime("%Y%m%d-%H%M%S") + ".json")
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(path)
    print(json.dumps(rows, ensure_ascii=True))
    if not all(row["player_mode_seen"] and (not args.offline_demo or row["demo_track_seen"]) for row in rows):
        raise SystemExit(1)

if __name__ == "__main__": main()
