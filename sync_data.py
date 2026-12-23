"""Convert attackjom's split data into the format used by the custom calculator."""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent / 'docs/assets/demo'

def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))

def sync(source, target=ROOT):
    data = source / 'data'
    files = read(data / 'manifest.json')['files']

    def part(name):
        filename = files[name]
        if not re.fullmatch(name + r'\.[a-zA-Z0-9_-]+\.json', filename):
            raise ValueError(f'Unexpected filename for {name}')
        return read(data / filename)

    outputs = {}
    for kind, fields in [('item', {'description': 'desc_th', 'script': 'script'}),
                         ('monster', {'stats': 'stats'})]:
        dest = target / 'data' / (kind + '.json')
        previous = read(dest)
        records = part(kind + '_core')
        if not records or len(records) < len(previous) * .9:
            raise ValueError(f'Unexpected drop in {kind} count')
        for field, suffix in fields.items():
            values = part(kind + '_' + suffix)
            if values.keys() != records.keys():
                raise ValueError(f'Incomplete {field} data')
            for key, row in records.items():
                if not key.isdecimal() or not isinstance(row['id'], int) or not row.get('name'):
                    raise ValueError(f'Invalid {kind} {key}')
                row[field] = values[key]
        # Preserve legacy IDs for saved presets and the existing enchant menus.
        outputs[dest] = previous | records
        print(kind, len(records), 'upstream,', len(outputs[dest])-len(records), 'legacy')
    for name in ['hp_sp_table.json', 'rune.json', 'item_k.json']:
        src = data / name
        if not read(src):
            raise ValueError(f'Empty {name}')
        outputs[target / 'data' / name] = src.read_bytes()
    for src in (source / 'images/items').glob('*.png'):
        if src.stem.isdecimal() and not src.is_symlink():
            outputs[target / 'images/items' / src.name] = src.read_bytes()
    for path, value in outputs.items():
        if isinstance(value, dict):
            value = json.dumps(value, ensure_ascii=False, indent=2).encode()
        if not path.exists() or path.read_bytes() != value:
            path.write_bytes(value)

if __name__ == '__main__':
    sync(Path(sys.argv[1]) / 'docs/assets/demo')
