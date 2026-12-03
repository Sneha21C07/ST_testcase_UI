#!/usr/bin/env python3
"""
Prepare source documents for requirements-catalog authoring.

- HLD PDF  -> plain text with '=====PAGE n=====' markers (requires: pip install pypdf)
- OCR Figma markdown (often one long line) -> one frame per line, split on a
  repeating frame-start marker (the application header that opens every frame).

Usage:
  python scripts/prepare_sources.py \
    --hld path/to/hld.pdf --hld-out work/hld.txt \
    --figma path/to/figma_ocr.md --figma-out work/figma_frames.txt \
    --frame-marker "File Edit View Navigate Query Tools Help"

Either source pair can be used on its own. --frame-marker is project-specific input,
never hardcoded; omit it to write the OCR text unchanged.
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path


def pdf_to_text(src: Path, dst: Path) -> int:
    from pypdf import PdfReader

    reader = PdfReader(str(src))
    dst.parent.mkdir(parents=True, exist_ok=True)
    with dst.open("w", encoding="utf-8") as out:
        for idx, page in enumerate(reader.pages, 1):
            out.write(f"\n=====PAGE {idx}=====\n{page.extract_text() or ''}")
    return len(reader.pages)


def split_frames(src: Path, dst: Path, marker: str) -> int:
    text = src.read_text(encoding="utf-8", errors="ignore")
    frames = re.split(f"(?={re.escape(marker)})", text) if marker else [text]
    dst.parent.mkdir(parents=True, exist_ok=True)
    with dst.open("w", encoding="utf-8") as out:
        for idx, frame in enumerate(frames):
            out.write(f"##### FRAME {idx} (chars={len(frame)})\n{frame.strip()}\n\n")
    return len(frames)


def main() -> int:
    parser = argparse.ArgumentParser(description="Prepare HLD and Figma OCR sources")
    parser.add_argument("--hld", help="HLD PDF path")
    parser.add_argument("--hld-out", help="Output text path for HLD")
    parser.add_argument("--figma", help="OCR Figma markdown path")
    parser.add_argument("--figma-out", help="Output path for framed OCR text")
    parser.add_argument("--frame-marker", default="", help="Text that starts each frame in the OCR output")
    args = parser.parse_args()

    if args.hld:
        if not args.hld_out:
            parser.error("--hld requires --hld-out")
        print(f"HLD pages written: {pdf_to_text(Path(args.hld), Path(args.hld_out))}")
    if args.figma:
        if not args.figma_out:
            parser.error("--figma requires --figma-out")
        print(f"Figma frames written: {split_frames(Path(args.figma), Path(args.figma_out), args.frame_marker)}")
    if not args.hld and not args.figma:
        parser.error("provide --hld and/or --figma")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
