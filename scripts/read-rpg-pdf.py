#!/usr/bin/env python3
"""Extract the user's RPG notes PDF into UTF-8 text for GitHub Actions."""
from pathlib import Path
import subprocess
import sys

pdf = Path("Новый документ.pdf")
out = Path("rpg_pdf_extracted.txt")
if not pdf.is_file():
    raise SystemExit(f"PDF not found: {pdf}")
subprocess.run(["pdftotext", "-layout", str(pdf), str(out)], check=True)
text = out.read_text(encoding="utf-8", errors="replace")
print("=== RPG PDF TEXT BEGIN ===")
print(text)
print("=== RPG PDF TEXT END ===")
print(f"Extracted {len(text)} characters into {out}")
