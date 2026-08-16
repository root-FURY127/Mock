import json
from datetime import datetime, timezone
from pathlib import Path

p = Path('log_store.json')
data = json.loads(p.read_text()) if p.exists() else []

for ip in ['10.0.0.1', '10.0.0.2', '10.0.0.3']:
    data.append({
        'stage': 'normal_traffic',
        'technique': 'N/A',
        'action': f'poll_{ip}',
        'target': ip,
        'timestamp': datetime.now(timezone.utc).isoformat()
    })

p.write_text(json.dumps(data, indent=2))
print('Added test normal_traffic events')