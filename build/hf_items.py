"""Hugging Face 评测集的篇目：把评测集和锁定考卷并成一份，AI 稿去掉署名行，量出照抄原文的比例。"""
import hashlib, json, re
from pathlib import Path
R = Path(__file__).resolve().parent.parent; rd = lambda f: [json.loads(l) for l in open(R / '_local' / f)]
SIGN = re.compile(r'(作者|记者|编辑|撰文|责编|责任编辑|来源|文)\s*[/|：:丨｜]|本报评论员|综合报道|^20\d\d年\d+月\d+日$')
STY = {'媒体稿': 'news', '自媒体': 'blog', '要自然': 'natural', '洗稿': 'rewrite'}; h = lambda s: hashlib.sha1(s.encode()).hexdigest()[:12]
def clean(t):
    L = t.strip().split('\n'); n = len(L); return '\n'.join(l for i, l in enumerate(L) if not (len(l) <= 60 and SIGN.search(l) and (i < 4 or i >= n - 3))).strip()      # 只查头尾几行里的署名
def copied(a, b, n=20):
    """连续 20 字以上和原文一样的部分占多少，最长一段多少字"""
    a, b = (re.sub(r'\s', '', t) for t in (a, b)); g = {b[i:i + n] for i in range(len(b) - n + 1)}; c = [False] * len(a)
    for i in range(len(a) - n + 1):
        if a[i:i + n] in g: c[i:i + n] = [True] * n
    m = r = 0
    for v in c: r = r + 1 if v else 0; m = max(m, r)
    return round(sum(c) / max(1, len(a)), 3), m
MAX, RUN = .1, 60      # 照抄原文超过一成，或者有一段连着抄了 60 字以上，就不放全文
RISK = re.compile('习近平|总书记|台独|涉嫌|诈骗|造假|被捕|受贿|性侵|猥亵|自杀|死亡|离婚|婚变|出轨|家暴|吸毒|判刑|暗杀|遇难|遗骸|以军|欺诈|违法|违建|贪污|偷税|剽窃|抄袭|https?://|www\\.|微信号|1[3-9]\\d{9}')      # AI 编的稿写到领导人、对真人真公司的指控、带网址或联系方式的，不放全文
def why(x):
    if x['style'] == 'rewrite': return 'rewrite'
    p, m = copied(x['text'], x['ref']); return 'copied' if p > MAX or m > RUN else 'sensitive' if RISK.search(x['text']) else ''
def items():
    """全部篇目。照抄太多的 AI 稿，有补稿就换成补稿（同题、同模型、同写法，只多一句「不要照抄」）。"""
    o = base(); f = R / '_local/hf/补稿.jsonl'; N = {(x['src'], x['model'], x['style']): x for x in map(json.loads, f.open())} if f.exists() else {}; bad = set((R / '_local/hf/取不回.txt').read_text().split()) if (R / '_local/hf/取不回.txt').exists() else set()
    o = [{**x, **({'text': n['text'], 'id': h(x['id'] + '补'), 'prompt': 'no-copy'} if (n := N.get((x['src'], x['model'], x['style']))) and x['label'] else {'prompt': 'plain'})} for x in o]; return [x for x in o if x['src'] not in bad]
def base():
    E = rd('eval/评测集.jsonl'); H = {x['id']: x for x in rd('eval/真人.jsonl')}; dup = {''.join(json.loads(p.read_text())['人']['text'].split())[:120] for p in (R / '_local/pairs').glob('*/*.json')}; o = []
    S = {'2026': 'test_2026', '2014-2016': 'test_old', '2018-2021': 'test_old'}
    for x in E:
        if x['组'] == 'C-ReD': continue
        if x['标签'] == '真人': o.append(dict(id=h(x['id']), split=S[x['组']], label=0, src=x['id'], model='', style='', text=x['text']))
        else: o.append(dict(id=h(x['题'] + x['来源'] + x['问法']), split=S[x['组']], label=1, src=x['题'], model=x['来源'], style=STY[x['问法']], text=clean(x['text']), ref=H[x['题']]['text']))
    J = {x['id']: x for x in rd('raw/seed_lock_h.jsonl') if ''.join(x['text'].split())[:120] not in dup}; sp = lambda i: 'test_old' if J[i]['卷'] == '老新闻' else 'unseen_2026'
    o += [dict(id=h(i), split=sp(i), label=0, src=i, model='', style='', text=x['text']) for i, x in J.items()]
    for p in sorted((R / '_local/pairs_lock').glob('*.json')):
        d = json.loads(p.read_text()); i = d['人']['id']
        if i in J: o += [dict(id=h(i + m + a['问法']), split=sp(i), label=1, src=i, model=m, style=STY[a['问法']], text=clean(a['text']), ref=d['人']['text']) for m, a in d['AI'].items()]
    return o
if __name__ == '__main__':
    from collections import Counter
    O = items(); print(len(O), '编号不重复', len({x['id'] for x in O}), Counter((x['split'], x['label']) for x in O)); raw = {}
    C = [(x, *copied(x['text'], x['ref'])) for x in O if x['label'] and x['style'] != 'rewrite']
    for a, b in ((.1, 60), (.15, 80), (.2, 100), (.3, 150)): print('照抄 ≤', a, '且最长 ≤', b, '：', sum(p <= a and m <= b for _, p, m in C), '/', len(C))
    print('还有署名', sum(bool(re.search(r'(作者|记者|编辑|撰文)\s*[/|：:丨｜]|本报评论员', x['text'])) for x in O if x['label'] and x['style'] != 'rewrite'))
