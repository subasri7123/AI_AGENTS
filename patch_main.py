import re

with open('/home/ubuntu/personal-ai-agent/api/main.py', 'r') as f:
    content = f.read()

with open('/home/ubuntu/personal-ai-agent/new_health.py', 'r') as f:
    new_health = f.read()

pattern = re.compile(r'@app\.get\("/api/health"\)\nasync def health\(\):.*?    }', re.DOTALL)

if 'from collections import deque' not in content:
    content = content.replace('from typing import', 'from collections import deque\nfrom typing import')

content = pattern.sub(new_health, content)

with open('/home/ubuntu/personal-ai-agent/api/main.py', 'w') as f:
    f.write(content)
