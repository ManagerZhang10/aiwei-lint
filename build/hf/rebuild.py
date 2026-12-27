"""Rebuild the human-written side of the benchmark from its original public pages. Standard library only.
重建真人稿：按 human.jsonl 里的链接回原站取正文，写到 human_text.jsonl。原文版权归各媒体，请只用于研究，不要再分发。

python3 rebuild.py                                  # web articles
python3 rebuild.py --news2016zh news2016zh_valid.json   # plus the 2014-2016 items; get the file from https://github.com/brightmart/nlp_chinese_corpus
"""
import argparse, hashlib, html, json, re, time, urllib.error, urllib.request
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
UA = {'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0.0.0 Safari/537.36'}
HERE = Path(__file__).resolve().parent
tag = lambda s: html.unescape(re.sub(r'<[^>]+>', '', s)); han = lambda s: len(re.findall(r'[\u4e00-\u9fff]', s))
noscript = lambda s, t='style|script': re.sub(rf'(?is)<({t})\b.*?</\1>', '', s)
digest = lambda s: hashlib.sha1(re.sub(r'\s', '', s).encode()).hexdigest()
def get(u, wait=.6):
    for k in range(4):
        try: b = urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=40).read(); time.sleep(wait); return b.decode('utf8', 'ignore')
        except urllib.error.HTTPError as e:
            if e.code in (403, 404, 410): return ''
            time.sleep(15 * (k + 1) if e.code == 429 else 3)
        except Exception: time.sleep(40 if 'archive.org' in u else 3)      # archive.org refuses connections when hit too fast
    return ''
def qq(u):
    h = get(u); m = re.search(r'"originContent":\{"text":"((?:[^"\\]|\\.)*)"', h)
    c = json.loads('"' + m[1] + '"') if m else (re.search(r'(?s)<div[^>]*(?:id="article-content"|class="[^"]*rich_media_content[^"]*")[^>]*>(.*?)</div>\s*(?:<div id="|<script)', h) or ['', ''])[1]
    c = tag(re.sub(r'(?i)</p>|<br\s*/?>|</h\d>|</div>', '\n', noscript(c)))
    return '\n'.join(s.strip() for s in c.splitlines() if s.strip() and not re.match(r'问\s*AI\s*[·•]', s.strip()) and not re.search(r'\{[^}]*:[^}]*\}|^[.#@][\w-]+.*[{,]$', s))
def netease(u):
    b = (re.search(r'(?s)<div class="post_body">(.*?)<div class="post_(?:statement|recommends|end|next)', get(u)) or ['', ''])[1]
    return '\n'.join(p for p in (tag(p).strip() for p in re.split(r'(?i)</p>|<br\s*/?>', noscript(b, 'script|style|video'))) if p)
def paper(u):
    h = get(u, .3); b = (re.search(r'(?is)<founder-content>(.*?)</founder-content>', h) or re.search(r'(?is)<div[^>]*id="?ozoom"?[^>]*>(.*?)</div>', h) or re.search(r'(?is)<div[^>]*id="?(?:articleContent|cont|contentMain)"?[^>]*>(.*?)</div>\s*<div', h) or ['', ''])[1]
    P = [tag(x).replace('\u3000', ' ').strip() for x in re.split(r'(?i)</p>|<br\s*/?>', noscript(b))]
    if sum(map(len, P)) < 300:
        P = [tag(x).replace('\u3000', ' ').replace('\xa0', ' ').strip() for x in re.findall(r'(?is)<p\b[^>]*>(.*?)</p>', noscript(h))]; P = [x for x in P if han(x) >= 12 and not re.search(r'版权|许可证|备案', x)]
    return '\n'.join(x for x in P if x)
def archive(u):
    h = noscript(get(u, 5), 'script|style|noscript|figcaption'); P = [tag(p).strip() for p in re.findall(r'(?is)<(?:p|h2|h3)\b[^>]*>(.*?)</(?:p|h2|h3)>', h)]
    return '\n'.join(p for p in P if han(p) >= 8 and not re.search(r'版权|转载|未经授权|备案|登录|注册|订阅|关注我们|责任编辑|虎嗅网立场|微信号|公众号：|扫码|原创文章|评论|客服|举报', p))
SIGN = re.compile(r'(作者|记者|编辑|撰文|责编|编审|校对|审核|监制|来源|图源|图片|摄影|摄|文|图|源|出品)\s*[/|：:丨｜]|^[（(]?(作者|本文|本报|图片|图源|来源)|综合报道|公众号|扫码|关注我们|^20\d\d年\d+月\d+日$')
TAIL = re.compile(r'来自网络|敬请期待|关注|校对|阅读原文|赞赏|微博|微信|更多|回复[“"]|App|APP|客户端|转载|版权|不构成|投资建议|联系|欢迎|点击|投稿|排版|责任|主编|亦有贡献|授权|声明|头图|题图|封面|来源|\\.(?:cn|com)|[A-Z]\\d{4}|^[\\W\\dA-Za-z]*$')
FULL = {',': '，', ':': '：', ';': '；', '?': '？', '!': '！'}; C = r'\u4e00-\u9fff，。！？；：、“”‘’（）《》【】…—'
def norm(t):
    """Same plain layout for both sides, so that nobody can win by counting blank lines or markdown marks.
    两边统一成同一种排版：去掉网址、markdown 记号、表格、分隔线、标题行、署名和图片说明行、文末的关注和版权信息、中英文之间的空格，标点统一成全角，全文并成一段。"""
    t = re.sub(r'(?s)<!--.*?-->|(?:<!--)?/?enp\w*-->', '', t); t = re.sub(r'(?s)\s20\d\d-\d\d-\d\d 00:00:00.*', '', t)      # 报纸网页带进来的页面信息
    t = re.sub(r'(?:https?://|www\.)[\w./?=&%#:~+-]+', '', t); t = re.sub(r'[（(](?:完|(?:本报|本刊|新华社|作者|记者|编辑|来源|图|文|摄影|实习生|责编)[^（）()\n]{0,40})[)）]', '', t)
    t = re.sub(r'(?s)```.*?```', '', t); t = re.sub(r'!?\[([^\]]*)\]\([^)]*\)', r'\1', t); L = []
    for l in t.splitlines():
        l = re.sub(r'[\u200b-\u200f\ufeff\u2028]', '', l); l = re.sub(r'^\s*(?:#{1,6}\s|>+|[-*+•·●■▲▼◆]\s*|\d{1,2}[.)]\s+)+', '', l); l = re.sub(r'\*{1,3}|_{2,}|`|~~', '', l).strip()
        if not l or l.startswith('|') or not re.search(r'[\u4e00-\u9fff]', l) or (len(l) <= 60 and SIGN.search(l)): continue
        l = re.sub(r'(?<=[\u4e00-\u9fff”"」）)])[,:;?!](?!\d|//)', lambda m: FULL[m[0]], l); l = re.sub(r'(?<=[\u4e00-\u9fff])\(([^()]*)\)', r'（\1）', l)
        l = re.sub(rf'(?<=[{C}])\s+|\s+(?=[{C}])', '', l); l = re.sub(r'\s+', ' ', l); l = re.sub(r'"([^"]*)"', r'“\1”', l); l = re.sub(r'—+|--+', '——', l); l = re.sub(r'…+|\.{3,}|。{2,}', '……', l)
        if re.search(r'[。！？；：…”」）]$', l): L.append(l)
        elif len(l) > 30 or l[-1] in '，、,.': L.append(re.sub(r'[，、,.]$', '', l) + '。')      # 不到 30 字又没有句末标点的，是标题、图注、人名，两边都不要
    S = re.findall(r'[^。！？]+[。！？]*[”」）]?|[。！？]+', ''.join(L))
    for _ in range(8):      # 文末的关注、版权、编辑信息
        if len(S) > 3 and len(S[-1]) <= 90 and TAIL.search(S[-1]): S.pop()
    return ''.join(S)
SITE = {'qq': qq, 'netease': netease, 'paper': paper, 'archive': archive}
def main():
    a = argparse.ArgumentParser(); a.add_argument('--news2016zh'); a.add_argument('--only', help='one origin: qq, netease, paper, archive'); a.add_argument('--out', default=str(HERE / 'human_text.jsonl')); a = a.parse_args()
    L = [json.loads(l) for l in (HERE / 'human.jsonl').open()]; L = [x for x in L if a.only in (None, x['origin'])]; T = {}; q = defaultdict(list)
    for x in L: q[(x['origin'], x['ref'].split('/')[2] if '/' in x['ref'] else '')].append(x)
    if a.news2016zh:
        want = {x['ref']: x['id'] for x in L if x['origin'] == 'news2016zh'}
        for l in open(a.news2016zh):
            d = json.loads(l)
            if d['news_id'] in want: T[want[d['news_id']]] = re.sub(r'\s*\n\s*', '\n', d['content'])
    def host(k):      # 每个站一条线，互不拖累
        with ThreadPoolExecutor(3 if k[0] != 'archive' else 1) as ex: return [(x['id'], t) for x, t in zip(q[k], ex.map(lambda x: SITE[k[0]](x['ref']), q[k]))]
    with ThreadPoolExecutor(8) as ex:
        for r in ex.map(host, [k for k in q if k[0] in SITE]): T.update((i, t) for i, t in r if han(t) >= 300)
    same = Counter(); al = Counter()
    with open(a.out, 'w') as f:
        for x in L:
            t = T.get(x['id']); k = x['origin']; al[k] += 1
            if t is None: same[k, 'missing'] += 1; continue
            same[k, 'identical' if digest(t) == x['sha1'] else 'close' if abs(han(t) - x['chars']) <= .05 * x['chars'] else 'changed'] += 1; f.write(json.dumps({**x, 'text': norm(t)}, ensure_ascii=False) + '\n')
    for k in al: print(f'{k:<11} {al[k]:>4}  ' + '  '.join(f'{s} {same[k, s]}' for s in ('identical', 'close', 'changed', 'missing')))
if __name__ == '__main__': main()
