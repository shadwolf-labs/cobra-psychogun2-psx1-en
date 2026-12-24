"""Play parts of the book in PCSX-Redux, turning a panel every 110 frames, a picture before each turn.
  python -X utf8 -I tools/playthrough.py DISC.cue OUTDIR FIRST-LAST [FIRST-LAST...] [--jobs 4]
Pages are counted through the whole book: chapters start at 1, 26, 50, 73, 97, 120, 143, 167; the last page is 187.
Starts from work/title.sstate (just before the title). The start page is written into the program in the emulator's memory
as it loads (0x8001F728 move s0,v0 -> li s0,page), so the disc is an ordinary one."""
import os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(R, "tools"))
import ltp
START = [1, 26, 50, 73, 97, 120, 143, 167, 188]
a = sys.argv[1:]; jobs = 4
if "--jobs" in a: i = a.index("--jobs"); jobs = int(a[i + 1]); del a[i:i + 2]
disc, out, parts = a[0], a[1], [tuple(map(int, p.split("-"))) for p in a[2:]]
PANELS = [sum(1 for r in ltp.records(n) if r[0] == 0x107a and r[2]) / (START[n] - START[n - 1]) for n in range(1, 9)]

def run(p):
    d = f"{out}/p{p[0]:03d}"; os.makedirs(d, exist_ok=True)
    turns = int(sum(PANELS[max(i for i in range(8) if START[i] <= g)] for g in range(p[0], p[1] + 1)) * 1.4) + 8
    q = ['{frame=20,press="CIRCLE"}', '{frame=620,press="CIRCLE"}', f'{{frame=621,patch=0x8001F728,old=0x00408021,value={0x24100000 | p[0]}}}']
    f = 1500
    for k in range(turns):
        q += [f'{{frame={f - 4},shot="s{k:03d}"}}', f'{{frame={f},press="CIRCLE"}}']; f += 110
    q += [f'{{frame={f},state="end"}}', f'{{frame={f + 5},quit=true}}']
    open(f"{d}/plan.lua", "w").write("return {" + ",\n".join(q) + "}")
    r = subprocess.run([sys.executable, "-X", "utf8", "-I", f"{R}/tools/redux.py", f"{d}/plan.lua", d, "--state", f"{R}/work/title.sstate",
                        "--bios", "us", "--disc", disc], capture_output=True, text=True, env=dict(os.environ, YM_REDUX_ARGS="-dynarec"), cwd=R)
    print(f"pages {p}: {turns} turns", re.findall(r"F\d+ patch.*", r.stdout), (r.stdout or r.stderr).strip().splitlines()[-1:], flush=True)

with ThreadPoolExecutor(jobs) as e: list(e.map(run, parts))
