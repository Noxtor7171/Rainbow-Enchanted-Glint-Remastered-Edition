#!/usr/bin/env sh
# Rebuild the resource-pack zip from src/.
set -eu
cd "$(dirname "$0")"
mkdir -p dist
python3 - <<'PY'
import json, zipfile
from pathlib import Path
meta = json.loads((Path('src') / 'pack.mcmeta').read_text())['pack']
ver = str(meta.get('max_format') or meta.get('pack_format') or 'unknown')
out = Path('dist') / f'Rainbow-Enchanted-Glint-{ver}.zip'
out.parent.mkdir(exist_ok=True)
with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
    for p in sorted(Path('src').rglob('*')):
        if p.is_file():
            z.write(p, p.relative_to('src'))
print(out)
PY
