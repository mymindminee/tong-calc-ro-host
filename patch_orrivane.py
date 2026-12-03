#!/usr/bin/env python3
"""Apply local Orrivane options to the upstream build; fail on changed anchors."""
import json
import pathlib
import re

root = pathlib.Path(__file__).resolve().parent / 'docs'
legacy = ('Acute', 'Tenacity', 'MasterArcher', 'Mettle', 'MagicEessence', 'Adamatine')
families = ('Acute_Jewel_', 'Tenacity_Jewel_', 'Master_A_Jewel_', 'Mettle_Jewel_', 'Magic_E_Jewel_', 'Adamatine_Jewel_', 'Affection_Jewel_')
names = [f'{family}{level}' for family in families for level in range(1, 11)]
data_path = root / 'assets/demo/data/item.json'
data = data_path.read_text(encoding='utf-8-sig')
items = json.loads(data)
# Divine Pride item IDs 312789–312798; vct is a positive reduction in this calculator.
added = {}
for level in range(1, 11):
    key = str(312788 + level)
    name = f'Affection Jewel {level}Lv'
    aegis = f'Affection_Jewel_{level}'
    if key in items:
        if items[key]['aegisName'] != aegis:
            raise SystemExit(f'Conflicting item ID {key}')
        continue
    added[key] = dict(items['312788'], id=int(key), aegisName=aegis, name=name, unidName=name,
                      description=f'MSP + {5 * level}%, reduces variable casting time by {3 * level}%.',
                      script={'spPercent': [str(5 * level)], 'vct': [str(3 * level)]})
if added:
    data = data.rstrip()[:-1].rstrip() + ',\n' + json.dumps(added, ensure_ascii=False, indent=2)[2:]
items.update(added)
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
entry = '{v:"Local Jewel update 03-12-2026",date:"03-12-2026",logs:["Orrivane Crown Jewel Enchant Lv.1-10: seven Jewel families. Existing Crown enchants use the same level with Jewel bonuses."]},'
source = re.sub(r'\{v:"Local update 03-12-2026",date:"03-12-2026",logs:\["Orrivane Crown Enchant Lv\.1-10:[^"\n]*"\]\},', '', source).replace(entry, '')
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
    original = text = asset.read_text(encoding='utf-8')
    if 'setModelByJSONString(e){' in text:
        crowns = [item['id'] for name, item in by_name.items() if name and name.startswith('LMN_Orrivane_C_') and item['id'] in range(401265, 401283)]
        mapping = {by_name[f'{old}{lv}']['id']: by_name[f'{new}{lv}']['id']
                   for old, new in zip(legacy, families) for lv in range(1, 11)}
        anchor = 'this.model=t,this.applyCustomMonsterStats(),this.syncConsumableSelections()}loadItemSet('
        text = re.sub(r';/\*orrivane-migrate\*/[^;]*;/\*end-orrivane\*/', ',', text)
        if text.count(anchor) != 1 or len(crowns) != 18:
            raise SystemExit('Orrivane preset migration anchor or crown data changed')
        migration = f'/*orrivane-migrate*/if({json.dumps(crowns)}.includes(Number(t.headUpper)))t.headUpperEnchant2=({json.dumps(mapping)})[Number(t.headUpperEnchant2)]??t.headUpperEnchant2;/*end-orrivane*/'
        text = text.replace(',' + anchor, ';' + migration + anchor)
        if '/*orrivane-migrate*/' not in text:
            raise SystemExit('Could not insert Orrivane migration')
    text = re.sub(r'(assets/demo/data/item\.json)(?:\?ro=[a-f0-9]+)?(?=")', rf'\1?ro={version}', text)
    updated = module_url.sub(lambda m: f'{m["name"]}?ro={version}', text)
    if updated != original:
        asset.write_text(updated, encoding='utf-8', newline='')
if added:
    json.loads(data)
    data_path.write_text(data + '\n', encoding='utf-8', newline='')
print('Orrivane Crown: 18 variants, seven Jewel families Lv.1-10')
