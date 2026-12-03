"""Bounded installed ttools smoke/latency check through an owned ConPTY."""
import json, os, queue, re, subprocess, threading, time
from pathlib import Path
import psutil
from winpty import PtyProcess

ANSI = re.compile(r"\x1b(?:\[[0-?]*[ -/]*[@-~]|\][^\x07]*(?:\x07|\x1b\\))")
ROOT = Path(os.environ.get("TTOOLS_QA_OUT", "artifacts/conpty-qa"))

def run_once(index):
    out = []
    q = queue.Queue()
    p = PtyProcess.spawn("cmd.exe /d /c ttools", dimensions=(42, 140), env=os.environ.copy())
    started = time.perf_counter()
    first = None
    post_enter_first = None
    first_player = None
    peak_rss = 0
    cpu_samples = []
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
            if after_enter and first_player is None and ("NOW PLAYING" in ANSI.sub("", chunk) or "PLAYER MODE" in ANSI.sub("", chunk)):
                first_player = stamp
            out.append(chunk)
            try:
                root = psutil.Process(p.pid)
                procs = [root] + root.children(recursive=True)
                rss = sum(x.memory_info().rss for x in procs if x.is_running())
                peak_rss = max(peak_rss, rss)
                cpu_samples.append(sum(x.cpu_percent(None) for x in procs if x.is_running()))
            except (psutil.Error, OSError): pass
    drain(1.5)
    before_enter = time.perf_counter()
    p.write("\r\n")
    drain(7.0, after_enter=True)
    response = ANSI.sub("", "".join(out)).replace("\r", "")
    p.write("\x11")
    drain(1.0)
    stop.set()
    try: p.close(force=True)
    except Exception: pass
    elapsed = time.perf_counter() - started
    return {
        "run": index,
        "first_output_s": round((first - started) if first else elapsed, 3),
        "enter_to_first_output_s": round((post_enter_first - before_enter) if post_enter_first else elapsed, 3),
        "enter_to_player_frame_s": round((first_player - before_enter) if first_player else elapsed, 3),
        "peak_rss_mb": round(peak_rss / 1024 / 1024, 1),
        "mean_cpu_percent_sampled": round(sum(cpu_samples) / len(cpu_samples), 1) if cpu_samples else None,
        "elapsed_s": round(elapsed, 3),
        "launcher_seen": "ПРИЛОЖЕНИЯ" in response or "APPLICATION" in response,
        "spotify_seen": "tspotify" in response.lower() or "spotify" in response.lower(),
        "tail": response[-1200:],
    }

def main():
    ROOT.mkdir(parents=True, exist_ok=True)
    rows = [run_once(i) for i in range(1, 4)]
    payload = {"command": "ttools", "selection": "Enter", "host": "ConPTY", "runs": rows}
    path = ROOT / (time.strftime("%Y%m%d-%H%M%S") + ".json")
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(path)
    print(json.dumps(rows, ensure_ascii=True))

if __name__ == "__main__": main()
