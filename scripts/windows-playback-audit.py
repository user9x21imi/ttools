"""One owned installed-ttools playback probe; never copies credentials."""
import json, os, queue, re, threading, time
from pathlib import Path
import numpy as np
import soundcard as sc
from winpty import PtyProcess

try:
    import sys
    pycaw_path = os.environ.get('TSPOTIFY_PYCAW_PATH')
    if pycaw_path: sys.path.insert(0, pycaw_path)
    from pycaw.pycaw import AudioUtilities
except Exception:
    AudioUtilities = None

ANSI = re.compile(r"\x1b(?:\[[0-?]*[ -/]*[@-~]|\][^\x07]*(?:\x07|\x1b\\))")

def main():
    q, chunks = queue.Queue(), []
    p = PtyProcess.spawn("cmd.exe /d /c ttools", dimensions=(42, 140), env=os.environ.copy())
    started = time.perf_counter()
    stop = threading.Event()
    def reader():
        while not stop.is_set():
            try:
                text = p.read(4096)
                if text: q.put((time.perf_counter(), text))
                elif not p.isalive(): break
            except (EOFError, OSError): break
    threading.Thread(target=reader, daemon=True).start()
    player_at = None
    engine_seen_at_player = False
    audio_session_pids = []
    audio_session_pids_after = []
    def drain(seconds):
        nonlocal player_at, engine_seen_at_player
        end = time.perf_counter() + seconds
        while time.perf_counter() < end:
            try: stamp, text = q.get(timeout=.05)
            except queue.Empty: continue
            clean = ANSI.sub('', text)
            chunks.append(clean)
            if player_at is None and ('NOW PLAYING' in clean or 'PLAYER MODE' in clean):
                player_at = stamp
                try:
                    engine_seen_at_player = any(
                        any(name in (x.info.get('name') or '').lower() for name in ('spotify_player', 'go-librespot'))
                        for x in __import__('psutil').process_iter(['name'])
                    )
                except Exception: pass
                if AudioUtilities:
                    try:
                        audio_session_pids = [s.Process.pid for s in AudioUtilities.GetAllSessions() if s.Process]
                    except Exception: pass
    drain(1.5)
    enter = time.perf_counter(); p.write('\r\n'); drain(7)
    if player_at is not None:
        p.write(' ')
    speaker = sc.default_speaker()
    loopbacks = sc.all_microphones(include_loopback=True)
    selected = next((m for m in loopbacks if m.name == speaker.name), None)
    rms = []
    baseline = []
    after_space = []
    capture_error = None
    if selected is not None:
        try:
            with selected.recorder(samplerate=16000, channels=2, blocksize=1600) as rec:
                end = time.perf_counter() + 1.0
                while time.perf_counter() < end:
                    data = rec.record(numframes=1600)
                    baseline.append(float(np.sqrt(np.mean(np.square(data.astype(np.float64))))))
                if player_at is not None:
                    p.write(' ')
                end = time.perf_counter() + 1.5
                while time.perf_counter() < end:
                    data = rec.record(numframes=1600)
                    after_space.append(float(np.sqrt(np.mean(np.square(data.astype(np.float64))))))
                if AudioUtilities:
                    try:
                        audio_session_pids_after = [s.Process.pid for s in AudioUtilities.GetAllSessions() if s.Process]
                    except Exception: pass
        except Exception as exc: capture_error = type(exc).__name__ + ': ' + str(exc)
    else:
        capture_error = 'no loopback matching default speaker'
    p.write('\x11'); drain(.5); stop.set()
    try: p.close(force=True)
    except Exception: pass
    rms = after_space
    spotify_audio_session_seen = bool(AudioUtilities) and any(
        any(name in __import__('psutil').Process(pid).name().lower() for name in ('spotify_player.exe', 'go-librespot.exe'))
        for pid in audio_session_pids_after
        if __import__('psutil').pid_exists(pid)
    )
    result = {
        'host': 'ConPTY', 'command': 'ttools', 'selection': 'Enter',
        'player_frame_s': round(player_at - enter, 3) if player_at else None,
        'speaker': speaker.name, 'loopback_selected': selected.name if selected else None,
        'rms_peak': max(rms) if rms else 0.0, 'rms_mean': float(np.mean(rms)) if rms else 0.0,
        'baseline_rms_mean': float(np.mean(baseline)) if baseline else 0.0,
        'after_space_rms_mean': float(np.mean(after_space)) if after_space else 0.0,
        'audio_delta': (float(np.mean(after_space)) - float(np.mean(baseline))) if after_space and baseline else 0.0,
        'capture_error': capture_error,
        # A non-zero speaker loopback can come from any application.  It is
        # evidence of system output only; real tSpotify playback requires a
        # Process-bound Windows Audio Session for either native backend.
        'real_audio_confirmed': bool(rms and max(rms) > 0.002 and spotify_audio_session_seen),
        'login5_ap_error_seen': any('login5' in x.lower() or 'service unavailable' in x.lower() for x in chunks),
        'native_backend_process_seen': engine_seen_at_player,
        'audio_session_pids_at_player': audio_session_pids,
        'audio_session_pids_after_space': audio_session_pids_after,
        'spotify_player_audio_session_seen': spotify_audio_session_seen,
        'tail': ''.join(chunks)[-1200:],
    }
    out = Path('artifacts/playback-audit'); out.mkdir(parents=True, exist_ok=True)
    path = out / (time.strftime('%Y%m%d-%H%M%S') + '.json')
    path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    print(path); print(json.dumps(result, ensure_ascii=True))
if __name__ == '__main__': main()
