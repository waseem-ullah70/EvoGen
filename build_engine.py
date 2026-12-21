"""Build the C++ engine locally, or use the supplied Windows executable."""
from pathlib import Path
import os
import shutil
import subprocess

root = Path(__file__).resolve().parent
source = root / "engine.cpp"
binary = root / ("engine.exe" if os.name == "nt" else "engine")


def build():
    compiler = shutil.which("g++")
    if not compiler:
        raise RuntimeError(
            "g++ is missing from PATH. On Windows, extract the complete "
            "EvoGen-Windows ZIP including engine.exe, or install MinGW-w64 "
            "and reopen the Anaconda Prompt."
        )
    args = [compiler, "-std=c++17", "-O2", "-finput-charset=UTF-8",
            "-fexec-charset=UTF-8", source, "-o", binary]
    if os.name == "nt":
        args += ["-static", "-lpsapi"]
    subprocess.run(args, check=True)


def ensure_engine():
    # ZIP extraction can change timestamps. Use the bundled Windows build
    # until the student explicitly rebuilds it with python build_engine.py.
    if not binary.exists():
        build()
    elif os.name != "nt" and source.stat().st_mtime_ns > binary.stat().st_mtime_ns:
        build()


if __name__ == "__main__":
    build()
    print("Built", binary)
