"""抓腾讯新闻公开频道列表里的近期文章，只存本机。被拦一次就停。用法：python3 -I fetch_qq.py <输出.jsonl> [每频道翻几页]"""
import html, json, re, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
UA = {'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0.0.0 Safari/537.36'}
out, pages = Path(sys.argv[1]), int(sys.argv[2]) if len(sys.argv) > 2 else 8
CH = sys.argv[3].split(',') if len(sys.argv) > 3 else ['news_news_tech', 'news_news_finance', 'news_news_auto', 'news_news_digi']
stop = False
def lst(ch):
    r = []
    for k in range(1, pages + 1):
        b = {'base_req': {'from': 'pc'}, 'forward': '1' if k == 1 else '2', 'qimei36': '0_aw', 'device_id': '0_aw', 'flush_num': k, 'channel_id': ch, 'item_count': 20}
        q = urllib.request.Request('https://i.news.qq.com/web_feed/getPCList', json.dumps(b).encode(), {**UA, 'Content-Type': 'application/json'})
        d = json.load(urllib.request.urlopen(q, timeout=20)).get('data') or []
        r += [dict(id=x['id'], title=x['title'], date=x['publish_time'][:10], source=(x.get('media_info') or {}).get('chl_name', ''), channel=ch) for x in d if str(x.get('articletype')) == '0']
        time.sleep(1)
    return r
def text(x):
    global stop
    if stop: return None
    try:
        h = urllib.request.urlopen(urllib.request.Request('https://new.qq.com/rain/a/' + x['id'], headers=UA), timeout=20).read().decode('utf8', 'ignore')
    except urllib.error.HTTPError as e:
        if e.code in (403, 429): stop = True
        return None
    except Exception: return None
    m = re.search(r'"originContent":\{"text":"((?:[^"\\]|\\.)*)"', h)
    c = json.loads('"' + m[1] + '"') if m else (re.search(r'(?s)<div[^>]*(?:id="article-content"|class="[^"]*rich_media_content[^"]*")[^>]*>(.*?)</div>\s*(?:<div id="|<script)', h) or ['', ''])[1]
    c = re.sub(r'(?is)<(style|script)\b.*?</\1>', '', c)
    c = re.sub(r'(?i)</p>|<br\s*/?>|</h\d>|</div>', '\n', c); c = html.unescape(re.sub(r'<[^>]+>', '', c))
    x['text'] = '\n'.join(s.strip() for s in c.splitlines() if s.strip() and not re.match(r'问\s*AI\s*[·•]', s.strip()) and not re.search(r'\{[^}]*:[^}]*\}|^[.#@][\w-]+.*[{,]$', s)); time.sleep(.6); return x
with ThreadPoolExecutor(4) as ex: L = {x['id']: x for r in ex.map(lst, CH) for x in r}
print('列表', len(L), '来源', len({x['source'] for x in L.values()}), flush=True)
with ThreadPoolExecutor(4) as ex: T = [x for x in ex.map(text, L.values()) if x]
ok = [x for x in T if len(re.findall(r'[\u4e00-\u9fff]', x['text'])) >= 600]
out.write_text(''.join(json.dumps(x, ensure_ascii=False) + '\n' for x in ok))
print('打开', len(T), '满 600 字', len(ok), '被拦' if stop else '')
