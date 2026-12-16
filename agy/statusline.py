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


def windows_flag(command):
    """Parse Windows quoting before checking options, excluding prompt values."""
    import ctypes as ct
    split = ct.windll.shell32.CommandLineToArgvW
    split.argtypes = [ct.c_wchar_p, ct.POINTER(ct.c_int)]
    split.restype = ct.POINTER(ct.c_wchar_p)
    count = ct.c_int()
    ptr = split(command, ct.byref(count))
    if not ptr:
        return None
    try:
        args = iter(ptr[1:count.value])
    finally:
        ct.windll.kernel32.LocalFree(ct.cast(ptr, ct.c_void_p))
    for arg in args:
        if arg == '--':
            break
        if arg in ('-i', '--prompt-interactive', '-p', '--print', '--prompt',
                   '--model', '--agent', '--mode', '--settings', '--add-dir',
                   '--conversation', '-r', '--effort', '--input-format',
                   '--output-format', '--json-schema', '--log-file', '--project',
                   '--print-timeout'):
            next(args, None)
        elif arg in ('--dangerously-skip-permissions', '--dangerously-skip-permissions=true'):
            return True
    return False


def windows_bypass():
    """True/False for a known agy launch, None when it cannot be verified."""
    root = os.getenv('SystemRoot')
    if not root:
        return None
    shell = os.path.join(root, 'System32', 'WindowsPowerShell', 'v1.0', 'powershell.exe')
    script = r"""
    $ErrorActionPreference = 'Stop'
    $p = %d
    $parents = @{}
    Get-CimInstance Win32_Process -Property ProcessId,ParentProcessId,Name | ForEach-Object {
        $parents[[int]$_.ProcessId] = $_
    }
    while ($p -gt 0 -and $parents.ContainsKey($p)) {
        $proc = $parents[$p]
        $parents.Remove($p)
        if ($proc.Name -eq 'agy.exe' -or $proc.Name -like 'agy.exe.*.old' -or $proc.Name -eq 'node.exe') {
            $cmd = (Get-CimInstance Win32_Process -Filter "ProcessId=$p" -Property CommandLine).CommandLine
            if (!$cmd) { exit 2 }
            if ($proc.Name -ne 'node.exe' -or $cmd -match '(?i)[\\/]agy[.](js|cjs|mjs)"?(\s|$)') {
                [Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
                [Console]::Write($cmd)
                exit 0
            }
        }
        $p = [int]$proc.ParentProcessId
    }
    exit 2
    """ % os.getppid()
    try:
        result = subprocess.run(
            [shell, '-NoProfile', '-NonInteractive', '-Command', script],
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL, timeout=2)
    except (OSError, subprocess.TimeoutExpired):
        return None
    if result.returncode or not result.stdout:
        return None
    return windows_flag(result.stdout.decode("utf-8", errors="replace"))


def agy_bypass():
    """親プロセスを辿り、agy が --dangerously-skip-permissions 付きで起動されたかを見る。

    agy は statusline の JSON にこの起動オプションを入れないため。
    """
    if sys.platform == 'win32':
        return windows_bypass()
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
bypass = agy_bypass()
if bypass is None:
    line += f'\n{PINK}permissions unknown{R}'
elif bypass:
    line += f'\n{PINK}⏵⏵ bypass permissions on{R}'
elif sys.platform == 'win32' and isinstance(data.get('cycle_mode'), str) and data['cycle_mode']:
    mode = data['cycle_mode'].replace('_', ' ').replace('-', ' ')
    line += f'\n{PINK}⏵⏵ {mode} mode on{R}'
print(line, end='')
