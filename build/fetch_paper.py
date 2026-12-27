"""取官媒电子报某些日期的稿子，只存本机。用法：python3 -I fetch_paper.py <zqb|jjrb|gmrb|rmrb> <年份标签> <输出.jsonl> <日期,...> [最多几篇]"""
import html, json, re, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urljoin
UA = {'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/143.0 Safari/537.36'}
p, tag, out, days = sys.argv[1], sys.argv[2], Path(sys.argv[3]), sys.argv[4].split(','); want = int(sys.argv[5]) if len(sys.argv) > 5 else 110
def get(u):
    for k in range(2):
        try: b = urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=25).read(); time.sleep(.3); return b.decode('utf8', 'ignore')
        except Exception: time.sleep(2)
    return ''
def first(d):
    y, m, a = d.split('-'); new = int(y) >= 2025
    return {('zqb', 1): f'http://zqb.cyol.com/pc/layout/{y}{m}/{a}/node_01.html', ('zqb', 0): f'http://zqb.cyol.com/html/{y}-{m}/{a}/nbs.D110000zgqnb_01.htm', ('jjrb', 1): f'http://paper.ce.cn/pc/layout/{y}{m}/{a}/node_01.html', ('jjrb', 0): f'http://paper.ce.cn/jjrb/html/{y}-{m}/{a}/node_2.htm',
            ('gmrb', 1): f'http://epaper.gmw.cn/gmrb/html/layout/{y}{m}/{a}/node_01.html', ('gmrb', 0): f'http://epaper.gmw.cn/gmrb/html/{y}-{m}/{a}/nbs.D110000gmrb_01.htm', ('rmrb', 1): f'https://paper.people.com.cn/rmrb/pc/layout/{y}{m}/{a}/node_01.html'}[(p, int(new))]
def day(d):
    u = first(d); h = get(u); N = {urljoin(u, x) for x in re.findall(r'href="?([^" >]*(?:node_\d+|nbs\.[^" >]*_\d+)\.html?)', h)} | {u}; L = set()
    for n in sorted(N)[:10]: L |= {(urljoin(n, x), d) for x in re.findall(r'href="?([^" >]*(?:content_\d+|nw\.[^" >]*)\.html?)', get(n) if n != u else h)}
    y, m, a = d.split('-'); return sorted(x for x in L if f'{y}{m}/{a}' in x[0] or f'{y}-{m}/{a}' in x[0])      # 侧栏里的旧闻不要
def art(a):
    u, d = a; h = get(u); b = (re.search(r'(?is)<founder-content>(.*?)</founder-content>', h) or re.search(r'(?is)<div[^>]*id="?ozoom"?[^>]*>(.*?)</div>', h) or re.search(r'(?is)<div[^>]*id="?(?:articleContent|cont|contentMain)"?[^>]*>(.*?)</div>\s*<div', h) or ['', ''])[1]
    P = [html.unescape(re.sub(r'<[^>]+>', '', x)).replace('\u3000', ' ').strip() for x in re.split(r'(?i)</p>|<br\s*/?>', re.sub(r'(?is)<(script|style)\b.*?</\1>', '', b))]
    if sum(len(x) for x in P) < 300:      # 旧版页面正文套在多层 div 里，直接收所有段落
        P = [html.unescape(re.sub(r'<[^>]+>', '', x)).replace('\u3000', ' ').replace('\xa0', ' ').strip() for x in re.findall(r'(?is)<p\b[^>]*>(.*?)</p>', re.sub(r'(?is)<(script|style)\b.*?</\1>', '', h))]
        P = [x for x in P if len(re.findall(r'[\u4e00-\u9fff]', x)) >= 12 and not re.search(r'版权|许可证|备案', x)]
    t = re.search(r'(?is)<founder-title>(.*?)</founder-title>', h) or re.search(r'(?is)<h[12][^>]*>(.*?)</h[12]>', h) or re.search(r'(?is)<title>(.*?)</title>', h)
    return dict(id=u, title=html.unescape(re.sub(r'<[^>]+>', '', t[1] if t else '')).strip(), date=d, source={'zqb': '中国青年报', 'jjrb': '经济日报', 'gmrb': '光明日报', 'rmrb': '人民日报'}[p], 期=tag, text='\n'.join(x for x in P if x))
with ThreadPoolExecutor(3) as ex: L = [x for r in ex.map(day, days) for x in r]
with ThreadPoolExecutor(4) as ex: T = list(ex.map(art, L[::max(1, len(L) // (want * 3))]))
ok = [x for x in T if len(re.findall(r'[\u4e00-\u9fff]', x['text'])) >= 900][:want]; out.write_text(''.join(json.dumps(x, ensure_ascii=False) + '\n' for x in ok)); print(p, tag, '链接', len(L), '打开', len(T), '满 900 字', len(ok))
