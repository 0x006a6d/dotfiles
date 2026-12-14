#!/usr/bin/env python3
"""agy statusline: Claude Code の ~/.claude/scripts/statusline.py と同じ表示"""
import json, os, subprocess, sys

data = json.load(sys.stdin)

R = '\033[0m'
BOLD = '\033[1m'
CYAN = '\033[38;2;100;200;230m'
PURPLE = '\033[38;2;200;130;230m'

RINGS = ['○', '◔', '◑', '◕', '●']

def gradient(pct):
    if pct < 50:
        r = int(pct * 5.1)
        return f'\033[38;2;{r};200;80m'
    else:
        g = int(200 - (pct - 50) * 4)
        return f'\033[38;2;255;{max(g, 0)};60m'

def ring(pct):
    idx = min(int(pct / 25), 4)
    return RINGS[idx]

def fmt(label, pct, label_style=BOLD):
    p = round(pct)
    return f'{label_style}{label}{R} {gradient(pct)}{ring(pct)} {p}%{R}'

model = data.get('model', {}).get('display_name', 'agy')
parts = [f'{BOLD}{model}{R}']

ctx = data.get('context_window', {}).get('used_percentage')
if ctx is not None:
    parts.append(fmt('ctx', ctx))

quota = data.get('quota') or {}
for key, label in (('gemini-5h', '5h'), ('gemini-weekly', '7d')):
    rem = (quota.get(key) or {}).get('remaining_fraction')
    if rem is not None:
        parts.append(fmt(label, (1 - rem) * 100))

cwd = (data.get('workspace', {}).get('current_dir')
       or data.get('cwd')
       or os.getcwd())
home = os.path.expanduser('~')
if cwd.startswith(home):
    cwd_display = '~' + cwd[len(home):]
else:
    cwd_display = cwd
parts.append(f'{CYAN}📁 {cwd_display}{R}')

try:
    branch = subprocess.run(
        ['git', '-C', cwd, 'branch', '--show-current'],
        capture_output=True, text=True, timeout=1
    ).stdout.strip()
    if branch:
        parts.append(f'{PURPLE}🌿 {branch}{R}')
except Exception:
    pass

PINK = '\033[38;2;255;135;175m'


def agy_bypass():
    """親プロセスを辿り、agy が --dangerously-skip-permissions 付きで起動されたかを見る。

    agy は statusline の JSON にこの起動オプションを入れないため。
    """
    pid = os.getppid()
    for _ in range(8):
        if pid <= 1:
            return False
        try:
            with open(f'/proc/{pid}/cmdline', 'rb') as f:
                argv = f.read().split(b'\0')
            with open(f'/proc/{pid}/stat') as f:
                ppid = int(f.read().rsplit(')', 1)[1].split()[1])
        except OSError:
            return False
        if argv and os.path.basename(argv[0].decode(errors='replace')) == 'agy':
            return b'--dangerously-skip-permissions' in argv
        pid = ppid
    return False


line = '  '.join(parts)
if agy_bypass():
    line += f'\n{PINK}⏵⏵ bypass permissions on{R}'
print(line, end='')
