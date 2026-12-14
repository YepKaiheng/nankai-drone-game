#!/usr/bin/env python3
"""构建 C++/WebAssembly 核心，并内嵌进可离线双击运行的 index.html。"""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
SOURCE = PROJECT / "cpp" / "sim_core.cpp"
OUTPUT = PROJECT / "wasm" / "nankai_core.js"
INDEX = PROJECT / "index.html"
DESKTOP_INDEX = PROJECT / "desktop" / "app" / "index.html"
START = "<!-- NANKAI_CPP_CORE_START -->"
END = "<!-- NANKAI_CPP_CORE_END -->"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--emcc", default=os.environ.get("EMCC", "emcc"), help="emcc 可执行文件路径")
    args = parser.parse_args()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    command = [
        args.emcc,
        str(SOURCE),
        "-std=c++17",
        "-sDEFAULT_TO_CXX=1",
        "-O3",
        "--bind",
        "-sMODULARIZE=1",
        "-sEXPORT_NAME=NankaiCore",
        "-sSINGLE_FILE=1",
        "-sENVIRONMENT=web,node",
        "-sALLOW_MEMORY_GROWTH=1",
        "-o",
        str(OUTPUT),
    ]
    print("Building C++ core...")
    subprocess.run(command, cwd=PROJECT, check=True)

    loader = OUTPUT.read_text(encoding="utf-8")
    # 防止生成代码中的字符串提前关闭 HTML script 标签。
    loader = loader.replace("</script", "<\\/script")
    html = INDEX.read_text(encoding="utf-8")
    a = html.index(START) + len(START)
    b = html.index(END, a)
    block = "\n<script>\n" + loader + "\n</script>\n"
    html = html[:a] + block + html[b:]
    INDEX.write_text(html, encoding="utf-8")
    DESKTOP_INDEX.write_text(html, encoding="utf-8")
    print(f"Wrote standalone {INDEX}")
    print(f"Synchronized {DESKTOP_INDEX}")


if __name__ == "__main__":
    main()
