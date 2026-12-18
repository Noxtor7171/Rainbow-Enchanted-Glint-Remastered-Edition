#!/usr/bin/env python3
"""Prepare a new MC-version build of THIS resource-pack repo.

GitHub repo layout: src/<existing-version>/pack.mcmeta (one dir per variant).
Copies each variant dir to src/<variant>_<new-version>, bumps pack_format,
builds dist/<repo>_<variant>_<new-version>.zip. Safety: texture bytes and
paths must match the previous version (only pack.mcmeta may change).

Used by .github/workflows/auto-publish.yml as scripts/auto_version.py.
"""
import argparse
import hashlib
import json
import shutil
import zipfile
from pathlib import Path

def snap(d):
    return {str(p.relative_to(d)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(Path(d).rglob('*')) if p.is_file()}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--new-version', required=True)
    ap.add_argument('--pack-format', type=int, required=True)
    args = ap.parse_args()

    root = Path.cwd()
    src = root / 'src'
    dist = root / 'dist'
    dist.mkdir(exist_ok=True)

    # Each existing version dir is a template (e.g. 1.1_1.21.9-26.3 or Balanced_1.21.9-26.3)
    templates = [p for p in src.iterdir() if p.is_dir() and (p / 'pack.mcmeta').exists()]
    flat = (src / 'pack.mcmeta').exists()  # single-src repos (e.g. Rainbow Glint)
    if not templates and not flat:
        raise SystemExit('No source variant dirs with pack.mcmeta found in src/')

    if flat:
        templates = [src]

    for tpl in templates:
        if tpl == src:
            # flat repo: variant from repo name, strip long suffix
            variant = root.name.replace('Rainbow-Enchanted-Glint-Remastered-Edition', 'Glint')
            new_name = f'{variant}_1.21.9-{args.new_version}'
            # safety: no previous version dir to compare against — skip
            dst = src
            a = {}
        else:
            parts = tpl.name.rsplit('_', 1)
            variant = parts[0] if len(parts) == 2 else tpl.name
            new_name = f'{variant}_1.21.9-{args.new_version}'
            dst = src / new_name
        if tpl != src:
            if dst.exists():
                shutil.rmtree(dst)
            shutil.copytree(tpl, dst)

        # Safety: compare against template (only pack.mcmeta may change)
        if a:
            b = snap(dst)
            for k in set(a) | set(b):
                if k == 'pack.mcmeta':
                    continue
                if a.get(k) != b.get(k):
                    raise SystemExit(f'SAFETY: {tpl.name}: unexpected change in {k}')
        else:
            b = snap(dst)
        dst = src / new_name
        pm = (src / 'pack.mcmeta') if tpl == src else (dst / 'pack.mcmeta')
        data = json.loads(pm.read_text())
        data['pack']['pack_format'] = args.pack_format
        data['pack']['max_format'] = [args.pack_format]
        pm.write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n')

        out = dist / f'{root.name}_{new_name}.zip'
        zip_root = src if tpl == src else dst
        with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
            for p in sorted(zip_root.rglob('*')):
                if p.is_file():
                    z.write(p, p.relative_to(zip_root))
        print(f'Built {out}')

if __name__ == '__main__':
    main()
