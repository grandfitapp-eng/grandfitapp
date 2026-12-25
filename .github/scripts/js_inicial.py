"""Falha se o JavaScript carregado ao abrir o app passar de 65.000 bytes comprimidos."""

import gzip
import re
import sys
from pathlib import Path

LIMIT = 65_000
dist = Path(sys.argv[1])
files = sorted(set(re.findall(r'/(assets/[^"]+\.js)', (dist / "index.html").read_text())))
size = sum(len(gzip.compress((dist / f).read_bytes())) for f in files)
print(f"JS inicial: {size} de {LIMIT} bytes")
sys.exit(0 if files and size < LIMIT else 1)
