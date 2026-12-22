import json
with open(r'G:\code\devoirs\security-audit-run\merged.json\findings.json', 'r', encoding='utf-8') as f:
    data = json.load(f)
for f in data['findings']:
    loc = f.get('location')
    if loc != 'ok':
        print('ID:', f.get('id'), 'File:', f.get('file'), 'Line:', f.get('line'), 'Location:', loc)