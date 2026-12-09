"""Headless DuckStation run (duckstation-regtest, shared at ~/develop/tools/duckstation): for FMV/MDEC checks,
since PCSX-Redux glitches on the videos even with the original disc.
  python3 tools/ds_run.py OUT --route work/qa/ng_house.txt --frames 6000 --every 30 [--cue CUE] [-- regtest args]
Route = the run.sh format ("N key" lines: hold key N frames, "-" = wait). Shots land in OUT/fNNNNNN.png (sheet.py
names). BIOS: DuckStation's own bios folder (~/Library/Application Support/DuckStation/bios)."""
import argparse, glob, os, re, shutil, subprocess, sys

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXE = os.path.expanduser('~/develop/tools/duckstation/duckstation-regtest')


def route_inputs(path, frames):
    """'N key' lines -> regtest -input args (press at the line's start frame, release N frames later); regtest
    refuses inputs at or past the run length, so the route is cut there."""
    args, frame = [], 0
    for line in open(path):
        p = line.split()
        if not p:
            continue
        n, key = int(p[0]), p[1]
        if frame + n >= frames:
            break
        if key != '-':
            b = key[:1].upper() + key[1:]
            args += ['-input', f'{frame}:1:{b}:1', '-input', f'{frame + n}:1:{b}:0']
        frame += n
    return args


def main():
    a = argparse.ArgumentParser()
    a.add_argument('out')
    a.add_argument('--route')
    a.add_argument('--frames', type=int, default=3000)
    a.add_argument('--every', type=int, default=60)
    a.add_argument('--cue', default=os.path.join(R, 'build', 'Kaisoku Tenshi - The Rapid Angel (English).cue'))
    a.add_argument('extra', nargs='*')
    o = a.parse_args()
    shutil.rmtree(o.out, ignore_errors=True)
    raw = os.path.join(o.out, 'raw')
    cmd = [EXE, '-dumpdir', raw, '-dumpinterval', str(o.every), '-frames', str(o.frames)]
    cmd += (route_inputs(o.route, o.frames) if o.route else []) + o.extra + ['--', os.path.abspath(o.cue)]
    rc = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode
    for f in glob.glob(os.path.join(raw, '*', 'frame_*.png')):
        n = int(re.search(r'frame_(\d+)', f).group(1))
        os.replace(f, os.path.join(o.out, f'f{n:06d}.png'))
    print(f'rc {rc}  shots {len(glob.glob(os.path.join(o.out, "f*.png")))}  log {glob.glob(os.path.join(raw, "*", "*.log"))}')
    sys.exit(rc)


if __name__ == '__main__':
    main()
