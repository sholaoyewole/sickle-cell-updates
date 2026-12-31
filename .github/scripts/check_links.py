"""Remove stories from news.json whose article link is dead.

Dead means the site answers 404 or 410 on two tries. Anything else (blocked
bots, timeouts, server errors) proves nothing, so the story stays and is logged.
"""
import json
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

DEAD = {404, 410}
RETRY_WAIT = 10  # seconds
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; news-link-check)", "Accept": "text/html,*/*"}


def fetch(url):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=HEADERS), timeout=20) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code
    except Exception as e:
        return type(e).__name__


def check(item):
    result = fetch(item["u"])
    if result in DEAD:
        time.sleep(RETRY_WAIT)
        result = fetch(item["u"])
    return result


path = sys.argv[1] if len(sys.argv) > 1 else "news.json"
with open(path, encoding="utf-8") as f:
    data = json.load(f)
items = data["items"]
with ThreadPoolExecutor(8) as pool:
    results = list(pool.map(check, items))

keep = []
for item, result in zip(items, results):
    if result in DEAD:
        print(f"REMOVED ({result}): {item['h']} {item['u']}")
    else:
        keep.append(item)
        if result != 200:
            print(f"kept, could not confirm ({result}): {item['u']}")

removed = len(items) - len(keep)
print(f"{len(items)} checked, {removed} removed")
if removed > len(items) / 4:
    sys.exit("Over a quarter of links look dead. That is more likely a fault than real, so nothing was changed.")
if removed:
    data["items"] = keep
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False)
