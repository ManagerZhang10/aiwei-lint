"""取 2018～2021 年存档的中文科技媒体文章（存档时间早于 ChatGPT）。只存本机。用法：python3 -I fetch_wayback.py <站点> <输出.jsonl> <篇数>"""
import html, json, random, re, sys, time, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
site, out, want = sys.argv[1], Path(sys.argv[2]), int(sys.argv[3])
UA = {'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/143.0 Safari/537.36'}
PRE = {'huxiu': [f'huxiu.com/article/{n}' for n in (24, 27, 30, 33, 36, 39, 42)], 'ifanr': [f'ifanr.com/{n}' for n in (100, 108, 115, 120, 126, 130, 137, 140)],
       'geekpark': [f'geekpark.net/news/{n}' for n in (226, 233, 240, 250, 260, 270, 280)], 'leiphone': [f'leiphone.com/news/{y}{m}' for y in (2018, 2019, 2020, 2021) for m in ('03', '09')]}[site]
def get(u, t=40):
    for k in range(3):
        try: return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=t).read()
        except urllib.error.HTTPError as e:
            if e.code == 429: time.sleep(20 * (k + 1))
            elif e.code in (403, 404): return b''
            else: time.sleep(3)
        except Exception: time.sleep(3)
    return b''
def cdx(p):
    r = get(f'https://web.archive.org/cdx/search/cdx?url={p}&matchType=prefix&from=2018&to=20211231&filter=statuscode:200&filter=mimetype:text/html&collapse=urlkey&limit=300&fl=timestamp,original').decode()
    return [l.split(' ') for l in r.splitlines() if re.search(r'/\d{5,}(\.html|/)?$|/\w{10,}\.html$', l)]
def art(x):
    ts, u = x; h = get(f'https://web.archive.org/web/{ts}id_/{u}').decode('utf8', 'ignore')
    h = re.sub(r'(?is)<(script|style|noscript|figcaption)\b.*?</\1>', '', h)
    t = html.unescape((re.search(r'(?is)<title>(.*?)</title>', h) or ['', ''])[1]).strip()
    P = [html.unescape(re.sub(r'<[^>]+>', '', p)).strip() for p in re.findall(r'(?is)<(?:p|h2|h3)\b[^>]*>(.*?)</(?:p|h2|h3)>', h)]
    P = [p for p in P if len(re.findall(r'[\u4e00-\u9fff]', p)) >= 8 and not re.search(r'版权|转载|未经授权|备案|登录|注册|订阅|关注我们|责任编辑|虎嗅网立场|微信号|公众号：|扫码|原创文章|评论|客服|举报', p)]
    return dict(id=u, title=re.split(r'[-|_–]', t)[0].strip(), date=f'≤{ts[:4]}-{ts[4:6]}', source=site, text='\n'.join(P))
with ThreadPoolExecutor(3) as ex: L = [x for r in ex.map(cdx, PRE) for x in r]
random.seed(7); random.shuffle(L); print(site, '可选', len(L), flush=True)
ok, n = [], 0
with ThreadPoolExecutor(4) as ex:
    for i in range(0, min(len(L), want * 3), 16):
        for x in ex.map(art, L[i:i + 16]):
            n += 1; k = len(re.findall(r'[\u4e00-\u9fff]', x['text']))
            if 800 <= k <= 6000: ok.append(x)
        out.write_text(''.join(json.dumps(x, ensure_ascii=False) + '\n' for x in ok))
        if len(ok) >= want: break
print(site, '打开', n, '合格', len(ok))
