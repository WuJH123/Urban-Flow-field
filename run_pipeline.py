"""Run acquisition, preprocessing and verification from any working directory."""
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent

if __name__ == '__main__':
    for executable in ('ffmpeg', 'ffprobe'):
        if shutil.which(executable) is None:
            raise SystemExit(f'{executable} is required on PATH')
    for script in ('download.py', 'process.py', 'verify.py'):
        subprocess.run([sys.executable, str(ROOT/'scripts'/script)], check=True, cwd=ROOT)
