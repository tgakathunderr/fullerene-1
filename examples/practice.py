"""Build and open the practice window. It is compiled with the C# compiler Windows ships with."""
from __future__ import annotations

import subprocess
import tempfile
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator, Tuple

HERE = Path(__file__).resolve().parent
COMPILER = Path(r"C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe")


@contextmanager
def practice_window(title: str, seconds: int = 60) -> Iterator[Tuple[object, Path]]:
    """The window as a body, and the file it writes to when a button is pressed."""
    from fullerene.bodies.windows import Window

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as place:
        program, log = Path(place) / "fullerene_practice.exe", Path(place) / "log.txt"
        subprocess.run([str(COMPILER), "/nologo", "/target:winexe", f"/out:{program}",
                        str(HERE / "practice_window.cs")], check=True, capture_output=True)
        running = subprocess.Popen([str(program), title, str(log), str(seconds)])
        try:
            until = time.time() + 15
            while True:
                try:
                    body = Window(title)
                    break
                except LookupError:
                    if time.time() > until:
                        raise
                    time.sleep(0.2)
            yield body, log
        finally:
            running.kill()
            running.wait(timeout=10)
