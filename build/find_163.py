"""从已抓的网易文章页里找出更多账号编号。用法：python3 -I find_163.py <ne.jsonl> <看几页>"""
import json, re, sys, time, urllib.request
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
UA = {'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0.0.0 Safari/537.36'}
seen, U = set(), []
for l in open(sys.argv[1]):
    x = json.loads(l)
    if x['source'] not in seen: seen.add(x['source']); U.append(x['id'])
U += ['https://www.163.com/', 'https://money.163.com/', 'https://tech.163.com/', 'https://auto.163.com/']
def g(u):
    try: h = urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=20).read().decode('utf8', 'ignore'); time.sleep(.5); return re.findall(r'dy/media/(T\d{10,})\.html', h) + re.findall(r'"(?:tid|sourceId)":"(T\d{10,})"', h)
    except Exception: return []
with ThreadPoolExecutor(4) as ex: c = Counter(t for r in ex.map(g, U[:int(sys.argv[2])]) for t in set(r))
print(' '.join(t for t, _ in c.most_common()))
