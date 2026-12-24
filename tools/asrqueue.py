"""Run several Whisper models one after another on work/asr/in, never starting while 2 or more Whisper jobs run on
the PC (user's rule).  python -X utf8 -I tools/asrqueue.py   -> work/asr/<model>/<clip>.srt"""
import glob, os, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import asr, paths
ANIME = r"C:\Users\Tim\Downloads\claude\Patlabor PSX\work\asr\models\faster-whisper-anime"
IN = os.path.join(paths.ROOT, "work", "asr", "in")

def running():
    ps = ("Get-CimInstance Win32_Process | ? { $_.CommandLine -match 'whisper' -and $_.Name -notmatch 'powershell|bash|cmd|pwsh' -and "
          "$_.CommandLine -notmatch 'asrqueue|mcp' } | % CommandLine")
    o = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True, errors="replace").stdout
    return len({l.strip() for l in o.splitlines() if l.strip()})

def main():
    os.chdir(IN)
    mov = sorted(glob.glob("mov_*.wav")); clips = sorted(glob.glob("c*.wav"))
    jobs = [("large-v2", "large-v2", mov, False), ("large-v2", "large-v2_vad", clips, True), (ANIME, "anime", mov + clips, False),
            ("large-v3", "large-v3", mov + clips, False)]
    for model, name, files, vad in jobs:
        out = os.path.join(paths.ROOT, "work", "asr", name)
        files = [f for f in files if not os.path.exists(os.path.join(out, f[:-4] + ".srt"))]
        if not files: continue
        n = running()
        while n >= 2:
            time.sleep(20); n = running()
        t = time.time(); print("start", name, len(files), "others running:", n, flush=True)
        print("  code", asr.run(model, out, files, vad), round(time.time() - t), "s", flush=True)

main()
