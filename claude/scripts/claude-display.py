"""Render the Windows status line without waiting for the Orca hook."""
import io
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile


def notify_orca(payload):
    hook = Path.home() / '.orca/agent-hooks/claude-statusline.cmd'
    if not os.getenv('ORCA_PANE_KEY'):
        return
    try:
        if not hook.is_file():
            return
        # The child inherits the temporary file as stdin. Windows removes it
        # when the last handle closes, even after this renderer exits.
        with tempfile.TemporaryFile() as source:
            source.write(payload)
            source.seek(0)
            subprocess.Popen([str(hook)], stdin=source, stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW)
    except OSError:
        pass


payload = sys.stdin.buffer.read()
notify_orca(payload)
sys.stdin = io.TextIOWrapper(io.BytesIO(payload), encoding='utf-8-sig')
runpy.run_path(str(Path(__file__).with_name('statusline.py')))
