#!/usr/bin/env python3
"""Apply local Orrivane options to the upstream build; fail on changed anchors."""
import json
import pathlib
import re

root = pathlib.Path(__file__).resolve().parent / 'docs'
families = ('Acute', 'Tenacity', 'MasterArcher', 'Mettle', 'MagicEessence', 'Adamatine')
names = [f'{family}{level}' for family in families for level in range(1, 11)]
items = json.loads((root / 'assets/demo/data/item.json').read_text(encoding='utf-8-sig'))
by_name = {item.get('aegisName'): item for item in items.values()}
missing = [name for name in names if name not in by_name or not by_name[name].get('script')]
if missing:
    raise SystemExit(f'Missing enchant records/scripts: {missing}')

pattern = re.compile(r'(name:"LMN_Orrivane_C_[A-Z]+",enchants:\[null,null,)(?:tn|\[[^\]]+\])(,en\])')
chunks = [(p, p.read_text(encoding='utf-8')) for p in root.glob('chunk-*.js')]
found = [(p, s) for p, s in chunks if pattern.search(s)]
if len(found) != 1:
    raise SystemExit(f'Expected one Orrivane chunk, found {len(found)}')
path, source = found[0]
replacement = json.dumps(names, separators=(',', ':'))
source, count = pattern.subn(lambda m: m.group(1) + replacement + m.group(2), source)
if count != 18:
    raise SystemExit(f'Expected 18 Orrivane Crowns, found {count}')
path.write_text(source, encoding='utf-8', newline='')

mains = [(p, p.read_text(encoding='utf-8')) for p in root.glob('main.*.js')]
mains = [(p, s) for p, s in mains if 'this.updates=[' in s]
if len(mains) != 1:
    raise SystemExit(f'Expected one changelog, found {len(mains)}')
path, source = mains[0]
# Keep the local entry first only until the next upstream update.
entry = '{v:"Local update 03-12-2026",date:"03-12-2026",logs:["Orrivane Crown Enchant Lv.1-10: Acute, Tenacity, Master Archer, Mettle, Magic Essence, Adamantine (original enchant data)"]},'
source = source.replace(entry, '')
if source.count('this.updates=[') != 1:
    raise SystemExit('Changelog anchor not unique')
anchor = 'this.updates=['
start = source.index(anchor) + len(anchor)
if not source.startswith('{v:"Renewal v30",', start):
    # Leave a newer upstream release first so its unread notice still fires.
    first_end = re.search(r'\]\},(?=\{v:)', source[start:])
    if first_end is None:
        raise SystemExit('Could not find the first upstream changelog entry')
    start += first_end.end()
source = source[:start] + entry + source[start:]
path.write_text(source, encoding='utf-8', newline='')
# Use one URL per module across entry, imports and preloads to avoid mixed cached builds.
from hashlib import sha256

version = sha256(pathlib.Path(__file__).read_bytes()).hexdigest()[:10]
module_url = re.compile(r'(?<=["\'])(?P<name>(?:\./)?(?:main\.|chunk-)[A-Z0-9]+\.js)(?:\?ro=[a-f0-9]+)?(?=["\'])')
for asset in [root / 'index.html', *(p for p, _ in chunks), path]:
    text = asset.read_text(encoding='utf-8')
    updated = module_url.sub(lambda m: f'{m["name"]}?ro={version}', text)
    if updated != text:
        asset.write_text(updated, encoding='utf-8', newline='')
print('Orrivane Crown: 18 variants, six original enchant families Lv.1-10')
