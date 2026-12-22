import json

with open(r'G:\code\devoirs\security-audit-run\merged.json\findings.json', 'r', encoding='utf-8') as f:
    data = json.load(f)

bad_count = 0
for f in data['findings']:
    loc = f.get('location')
    if loc != 'ok':
        bad_count += 1
        print(f"ID: {f.get('id')}, File: {f.get('file')}, Line: {f.get('line')}, Location: {loc}")
        print(f"  Path: {f.get('path', '')[:100]}")
        print()

print(f"Total bad locations: {bad_count}")