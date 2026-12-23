#!/usr/bin/env python3
"""Apply local Orrivane options to the upstream build; fail on changed anchors."""
import json
import pathlib
import re

root = pathlib.Path(__file__).resolve().parent / 'docs'
# User wants the original enchants (e.g. 'Magic Essence Lv. 10', MATK% + FCT), not the Jewel versions.
families = ('Acute', 'Tenacity', 'MasterArcher', 'Mettle', 'MagicEessence', 'Adamatine')
jewels = ('Acute_Jewel_', 'Tenacity_Jewel_', 'Master_A_Jewel_', 'Mettle_Jewel_', 'Magic_E_Jewel_', 'Adamatine_Jewel_')
names = [f'{family}{level}' for family in families for level in range(1, 11)]
data_path = root / 'assets/demo/data/item.json'
items = json.loads(data_path.read_text(encoding='utf-8-sig'))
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
entry = '{v:"Local update 05-12-2026",date:"05-12-2026",logs:["Orrivane Crown Enchant Lv.1-10: back to the original enchants (Acute, Tenacity, Master Archer, Mettle, Magic Essence, Adamantine). Saved Jewel enchants convert to the same level."]},'
source = re.sub(r'\{v:"Local (?:Jewel )?update [0-9-]+",date:"[0-9-]+",logs:\["Orrivane Crown[^"\n]*"\]\},', '', source)
if source.count('this.updates=[') != 1:
    raise SystemExit('Changelog anchor not unique')
anchor = 'this.updates=['
start = source.index(anchor) + len(anchor)
release = {
    'v': 'Local update 23-12-2026',
    'date': '23-12-2026',
    'logs': [
        'เปลี่ยน Skill Version เป็นปุ่ม GGT, Lv275 Update และ KRO 2026 Patch',
        'เริ่มต้นด้วย 1 สกิล เปิด “ใช้มากกว่า 1 สกิล” เพื่อเลือก Skill 2–4',
        'Betelgeuse เลือก Dmg.Taken ได้ 100%, 10%, 1%, 0.1% หรือใช้ค่าตาม DEF Lv.',
        'คงแผง Consumable และซิงก์ข้อมูลไอเทมกับมอนสเตอร์ทุก 6 ชั่วโมง',
    ],
}
monster_release = {
    'v': 'Local update 23-12-2026.2',
    'date': '23-12-2026',
    'logs': ['ตั้ง Dmg.Taken แยกได้ทุกมอนสเตอร์ ทั้งชุดหลักและ Compare กด “ค่าเดิม” เพื่อคืนค่า หรือ “ตาม DEF Lv.” สำหรับ Betelgeuse'],
}
monster_entry = json.dumps(monster_release, ensure_ascii=False, separators=(',', ':')) + ','
source = source.replace(monster_entry, '')
release_entry = json.dumps(release, ensure_ascii=False, separators=(',', ':')) + ','
source = source.replace(release_entry, '')
source = source[:start] + monster_entry + release_entry + entry + source[start:]
path.write_text(source, encoding='utf-8', newline='')
# Use one URL per module across entry, imports and preloads to avoid mixed cached builds.
from hashlib import sha256

digest = sha256(pathlib.Path(__file__).read_bytes())
for filename in ('item', 'monster', 'item_k', 'hp_sp_table', 'rune'):
    digest.update((data_path.parent / (filename + '.json')).read_bytes())
version = digest.hexdigest()[:10]
module_url = re.compile(r'(?<=["\'])(?P<name>(?:\./)?(?:main\.|chunk-)[A-Z0-9]+\.js)(?:\?ro=[a-f0-9]+)?(?=["\'])')
for asset in [root / 'index.html', root / 'new/index.html', *(p for p, _ in chunks), path]:
    if not asset.exists():
        continue
    original = text = asset.read_text(encoding='utf-8')
    if 'setModelByJSONString(e){' in text:
        crowns = [item['id'] for name, item in by_name.items() if name and name.startswith('LMN_Orrivane_C_') and item['id'] in range(401265, 401283)]
        mapping = {by_name[f'{old}{lv}']['id']: by_name[f'{new}{lv}']['id']
                   for old, new in zip(jewels, families) for lv in range(1, 11)}
        anchor = 'this.model=t,this.applyCustomMonsterStats(),this.syncConsumableSelections()}loadItemSet('
        text = re.sub(r';/\*orrivane-migrate\*/[^;]*;/\*end-orrivane\*/', ',', text)
        if text.count(anchor) != 1 or len(crowns) != 18:
            raise SystemExit('Orrivane preset migration anchor or crown data changed')
        migration = f'/*orrivane-migrate*/if({json.dumps(crowns)}.includes(Number(t.headUpper)))t.headUpperEnchant2=({json.dumps(mapping)})[Number(t.headUpperEnchant2)]??t.headUpperEnchant2;/*end-orrivane*/'
        text = text.replace(',' + anchor, ';' + migration + anchor)
        if '/*orrivane-migrate*/' not in text:
            raise SystemExit('Could not insert Orrivane migration')
    text = re.sub(r'(assets/demo/data/(?:item|monster|item_k|hp_sp_table|rune)\.json)(?:\?ro=[a-f0-9]+)?(?=")', rf'\1?ro={version}', text)
    updated = module_url.sub(lambda m: f'{m["name"]}?ro={version}', text)
    if updated != original:
        asset.write_text(updated, encoding='utf-8', newline='')
print('Orrivane Crown: 18 variants, six original enchant families Lv.1-10')
