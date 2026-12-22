import json
with open(r'G:\code\devoirs\security-audit-run\merged.json\findings.json', 'r', encoding='utf-8') as f:
    data = json.load(f)

print("Total findings:", len(data['findings']))
loc_counts = {}
for f in data['findings']:
    loc = f.get('location', 'MISSING')
    loc_counts[loc] = loc_counts.get(loc, 0) + 1
    if loc != 'ok':
        print(f"ID: {f.get('id')}, File: {f.get('file')}, Line: {f.get('line')}, Location: {loc}")

print("\nLocation counts:")
for k, v in loc_counts.items():
    print(f"  {k}: {v}")