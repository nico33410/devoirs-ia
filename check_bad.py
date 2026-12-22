import json
with open(r'G:\code\devoirs\security-audit-run\merged.json\findings.json', 'r', encoding='utf-8') as f:
    data = json.load(f)
for f in data['findings']:
    lc = f.get('location_check')
    if lc and 'bad' in str(lc).lower():
        print('ID:', f.get('id', 'N/A'), 'File:', f.get('file'), 'Line:', f.get('line'))
        print('  Location check:', lc)
        print()