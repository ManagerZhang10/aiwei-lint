"""抓网易号公开页面上的科技稿，只存本机。被拦一次就停。用法：python3 -I fetch_163.py <输出.jsonl> <最多几篇> <账号编号>..."""
import html, json, os, re, sys, time, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
UA = {'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0.0.0 Safari/537.36'}
out, want, acc = Path(sys.argv[1]), int(sys.argv[2]), sys.argv[3:]; stop = False
def get(u):
    global stop
    if stop: return ''
    try: r = urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=20).read().decode('utf8', 'ignore'); time.sleep(.6); return r
    except urllib.error.HTTPError as e:
        if e.code in (403, 429): stop = True
        return ''
    except Exception: return ''
U = []
for p in ['https://tech.163.com/', 'https://digi.163.com/', 'https://tech.163.com/smart/'] + [f'https://www.163.com/dy/media/{t}.html' for t in acc]:
    L = list(dict.fromkeys(re.findall(r'https?://www\.163\.com/(?:dy|tech|digi)/article/\w+\.html', get(p)))); print(p, len(L), flush=True); U += L[:int(os.environ.get("CAP", 60))]
U = list(dict.fromkeys(U))[:want]
def art(u):
    h = get(u)
    if not h: return None
    b = (re.search(r'(?s)<div class="post_body">(.*?)<div class="post_(?:statement|recommends|end|next)', h) or ['', ''])[1]
    b = re.sub(r'(?is)<(script|style|video)\b.*?</\1>', '', b); P = [html.unescape(re.sub(r'<[^>]+>', '', p)).strip() for p in re.split(r'(?i)</p>|<br\s*/?>', b)]
    d = re.search(r'20\d\d-\d\d-\d\d', h); s = re.search(r'来源: ?(?:<[^>]+>)?\s*([^<\n]{2,24})', h) or re.search(r'"(?:tname|source)":"([^"]+)"', h)
    ai = [html.unescape(re.sub(r'<[^>]+>', '', x)).strip() for x in re.findall(r'[^\n<>]{0,40}(?:AI生成|AI 生成|由AI|AI辅助|人工智能生成|AI创作)[^\n<>]{0,40}', h)]
    return dict(id=u, title=html.unescape((re.search(r'<title>(.*?)[|_]', h, re.S) or ['', ''])[1]).strip(), date=d[0] if d else '', source=s[1].strip() if s else '', 声明=ai[:3], text='\n'.join(p for p in P if p))
with ThreadPoolExecutor(4) as ex: T = [x for x in ex.map(art, U) if x]
ok = [x for x in T if len(re.findall(r'[\u4e00-\u9fff]', x['text'])) >= 600]; out.write_text(''.join(json.dumps(x, ensure_ascii=False) + '\n' for x in ok)); print('打开', len(T), '满 600 字', len(ok), '被拦' if stop else '')
from collections import Counter; print(Counter(x['source'] for x in ok).most_common(25)); print(Counter(s for x in ok for s in x['声明']).most_common(12))
