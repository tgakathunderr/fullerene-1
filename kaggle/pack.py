"""Build and send Kaggle notebooks, each with all the code inside it. Free CPU sessions only.

    python kaggle/pack.py NAME --user YOU "scripts/make_model.py --out /kaggle/working --minutes 90"
    python kaggle/pack.py NAME --user YOU "..." --push        # also start it, as a private notebook

The code travels as a zip with its hash, so a model can be traced back to what made it."""
from __future__ import annotations

import argparse
import base64
import hashlib
import io
import json
import subprocess
import textwrap
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUILT = ROOT / "kaggle" / "built"
CARRIED = ("fullerene", "scripts", "tests", "pyproject.toml", "README.md", "LICENSE", "NOTICE")
KINDS = {".py", ".js", ".toml"}  # and the files named above; nothing else travels
EPOCH = (2026, 1, 1, 0, 0, 0)  # one fixed date, so the same code packs to the same bytes
KAGGLE = Path.home() / ".venvs" / "kaggle" / "Scripts" / "kaggle.exe"

UNPACK = '''
import base64, hashlib, io, pathlib, zipfile
code = base64.b64decode("".join(CODE.split()))
assert hashlib.sha256(code).hexdigest() == "{digest}", "the code in this notebook is damaged"
zipfile.ZipFile(io.BytesIO(code)).extractall("/tmp/fullerene")
print("code {short}")
'''

READY = '''
%%bash
set -euo pipefail
cd /tmp/fullerene
pip install -q uv
uv venv -q --clear --python 3.12 /tmp/env
uv pip install -q --python /tmp/env/bin/python numpy pytest playwright{torch}
uv pip install -q --python /tmp/env/bin/python --no-deps miniwob
/tmp/env/bin/python -m playwright install --with-deps chromium > /tmp/browser.log 2>&1 || (tail -20 /tmp/browser.log; exit 1)
nproc; free -g | head -2
/tmp/env/bin/python -m pytest -q
'''

RUN = '''
import subprocess
COMMAND = r"""
set -euo pipefail
export PYTHONUNBUFFERED=1 OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2
{command}
"""
job = subprocess.Popen(["bash", "-c", COMMAND], cwd="/tmp/fullerene", text=True,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
for line in job.stdout:  # shown as it comes, so a long run can be watched
    print(line, end="", flush=True)
assert job.wait() == 0, "the run failed"
'''


def code_zip() -> bytes:
    body = io.BytesIO()
    with zipfile.ZipFile(body, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as packed:
        for name in CARRIED:
            at = ROOT / name
            for path in [at] if at.is_file() else sorted(p for p in at.rglob("*") if p.is_file()):
                carried = path == at or path.suffix in KINDS
                hidden = any(p.startswith((".", "__pycache__")) for p in path.relative_to(ROOT).parts)
                if carried and not hidden and not path.is_symlink():
                    inside = path.relative_to(ROOT).as_posix()
                    packed.writestr(zipfile.ZipInfo(inside, EPOCH), path.read_bytes(),
                                    zipfile.ZIP_DEFLATED)
    return body.getvalue()


def _cell(text: str) -> dict:
    return {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [],
            "source": text.strip("\n").splitlines(keepends=True)}


def notebook(command: str) -> dict:
    code = code_zip()
    digest = hashlib.sha256(code).hexdigest()
    body = "\n".join(textwrap.wrap(base64.b64encode(code).decode(), 120))
    torch = (" torch --extra-index-url https://download.pytorch.org/whl/cpu"
             " --index-strategy unsafe-best-match") if "backprop" in command else ""
    run = " &&\n".join("/tmp/env/bin/python " + c.strip() for c in command.split(";;"))
    cells = [_cell(f'CODE = """\n{body}\n"""'),
             _cell(UNPACK.format(digest=digest, short=digest[:12])),
             _cell(READY.replace("{torch}", torch)), _cell(RUN.replace("{command}", run))]
    return {"cells": cells, "nbformat": 4, "nbformat_minor": 4, "metadata": {
        "kernelspec": {"name": "python3", "display_name": "Python 3", "language": "python"},
        "language_info": {"name": "python"}}}


def main() -> None:
    ask = argparse.ArgumentParser(description=__doc__)
    ask.add_argument("name")
    ask.add_argument("command", help="what to run; separate several with ;;")
    ask.add_argument("--push", action="store_true")
    ask.add_argument("--user", required=True, help="your Kaggle user name")
    a = ask.parse_args()
    home = BUILT / a.name
    home.mkdir(parents=True, exist_ok=True)
    (home / "run.ipynb").write_text(json.dumps(notebook(a.command)), encoding="utf-8")
    (home / "kernel-metadata.json").write_text(json.dumps({
        "id": f"{a.user}/{a.name}", "title": a.name, "code_file": "run.ipynb",
        "language": "python", "kernel_type": "notebook", "is_private": True,
        "enable_gpu": False, "enable_tpu": False, "enable_internet": True,
        "dataset_sources": [], "competition_sources": [], "kernel_sources": []}, indent=1),
        encoding="utf-8")
    print(home, f"{(home / 'run.ipynb').stat().st_size / 1e3:.0f} KB")
    if a.push:
        subprocess.run([str(KAGGLE), "kernels", "push", "-p", str(home)], check=True)


if __name__ == "__main__":
    main()
