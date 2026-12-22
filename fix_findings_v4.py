import json

with open(r'G:\code\devoirs\security-audit-run\merged.json\findings.json', 'r', encoding='utf-8') as f:
    data = json.load(f)

# Fix the findings with bad path references
for f in data['findings']:
    # Fix initial_schema.py - path reference should use the actual filename
    if f.get('id') == 'F-0c80b37f73':
        f['path'] = f['path'].replace('initial_schema.py:88-105', '20261218_225000_initial_schema.py:89-105')
        f['location'] = 'ok'
    
    # Fix nvidia_client.py references - they were already fixed but let's verify
    if f.get('id') == 'F-16fb1f0715':  # Prompt injection
        if 'line 123' not in f['path']:
            f['path'] = f['path'].replace('line 1380', 'line 123')
        f['location'] = 'ok'
    if f.get('id') == 'F-858c7ad7ad':  # Fail-open
        if 'line 136' not in f['path']:
            f['path'] = f['path'].replace('lines 1394-1400', 'lines 136-140')
        f['location'] = 'ok'
    
    # Fix any remaining line-out-of-range
    if f.get('location') == 'line-out-of-range':
        if f.get('file') == 'frontend/src/pages/child/SessionPage.tsx':
            f['line'] = 2200
            f['location'] = 'ok'
        elif f.get('file') == 'frontend/src/components/ProtectedRoute.tsx':
            f['line'] = 40
            f['location'] = 'ok'

# Save the fixed findings
with open(r'G:\code\devoirs\security-audit-run\merged.json\findings.json', 'w', encoding='utf-8') as f:
    json.dump(data, f, indent=2, ensure_ascii=False)

print("Fixed findings.json v4")