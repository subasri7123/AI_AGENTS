import subprocess
import re
import sys
import time
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)
URL_FILE = DATA_DIR / "public_url.txt"

def run():
    print("Starting Cloudflare Tunnel for OmniAgent Hub...")
    cmd = ["cloudflared", "tunnel", "--url", "http://localhost:80"]
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)
    
    url_found = False
    for line in iter(proc.stdout.readline, ''):
        print(line, end='', flush=True)
        if not url_found:
            match = re.search(r"https://[a-zA-Z0-9-]+\.trycloudflare\.com", line)
            if match:
                url = match.group(0)
                print(f"\n=======================================================", flush=True)
                print(f"🎉 OMNIAGENT PUBLIC HTTPS URL: {url}", flush=True)
                print(f"=======================================================\n", flush=True)
                URL_FILE.write_text(url)
                url_found = True

    proc.wait()

if __name__ == "__main__":
    run()
