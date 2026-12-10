"""route_char.py N [KEY] > route: boot -> title -> Game Start -> character select, N presses of KEY (default right),
confirm, then into the character's intro. Based on tools/routes/natsumi_to_intro.txt (select visible ~f3150,
confirmed by the Start at ~f3244)."""
import sys, os
n = int(sys.argv[1]); key = sys.argv[2] if len(sys.argv) > 2 else 'right'
src = os.path.join(os.path.dirname(__file__), '..', 'routes', 'natsumi_to_intro.txt')
t, out, done = 0, [], False
for l in open(src):
    w, k = l.split()
    if not done and k == '-' and t >= 3158 and n:
        out += [f'4 {key}', '20 -'] * n
        done = True
    out.append(l.strip()); t += int(w)
print('\n'.join(out))
