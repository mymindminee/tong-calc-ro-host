import json
import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
FAMILIES = ('Acute', 'Tenacity', 'MasterArcher', 'Mettle', 'MagicEessence', 'Adamatine')

class OrrivaneTests(unittest.TestCase):
    def test_all_crowns_have_each_original_enchant_level(self):
        data = json.loads((ROOT / 'docs/assets/demo/data/item.json').read_text(encoding='utf-8-sig'))
        names = {item['aegisName']: item for item in data.values()}
        expected = [f'{name}{level}' for name in FAMILIES for level in range(1, 11)]
        for name in expected:
            self.assertIn(name, names)
            self.assertTrue(names[name].get('script'), name)
        chunks = list((ROOT / 'docs').glob('chunk-*.js'))
        matches = []
        for path in chunks:
            source = path.read_text(encoding='utf-8')
            matches.extend(re.findall(r'name:"LMN_Orrivane_C_[A-Z]+",enchants:\[null,null,(\[[^\]]+\]),en\]', source))
        self.assertEqual(len(matches), 18)
        for value in matches:
            self.assertEqual(json.loads(value), expected)
        self.assertEqual(names['MagicEessence10']['script'], {'matkPercent':['44'], 'fct':['1']})
        self.assertEqual(names['Acute10']['script'], {'criDmg':['170'], 'cri':['30']})

    def test_changelog_and_fourth_slot(self):
        source = ''.join(p.read_text(encoding='utf-8') for p in (ROOT / 'docs').glob('main.*.js'))
        self.assertEqual(source.count('Orrivane Crown Enchant Lv.1-10'), 1)
        chunk = next(p.read_text(encoding='utf-8') for p in (ROOT / 'docs').glob('chunk-*.js') if 'name:"LMN_Orrivane_C_DK"' in p.read_text(encoding='utf-8'))
        self.assertEqual(len(re.findall(r'name:"LMN_Orrivane_C_[A-Z]+",enchants:\[null,null,\[[^\]]+\],en\]', chunk)), 18)

if __name__ == '__main__':
    unittest.main()
