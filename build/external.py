"""外部检验：这些稿子都没参与训练。用法：python3 build/external.py <C-ReD 的 benchmark data 目录> [逐句标了作者或 AI 的稿子.json]"""
import csv, json, random, re, statistics as st, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
R = Path(__file__).resolve().parent.parent; sys.path[:0] = [str(R), str(R / 'build')]
from aiwei import D, pct, score; from feats import han
L = R / '_local/raw'; rd = lambda f: [json.loads(l) for l in (L / f).open()]
def z(t): return score(t)[0]
def auc(p, n): return sum((a > b) + .5 * (a == b) for a in p for b in n) / len(p) / len(n)
def main():
    csv.field_size_limit(10**9); rng = random.Random(0); src = re.search(r"PRO = set\('([^']+)'", (R / 'build/pick_2026.py').read_text())[1].split(); used = {json.loads(l)['id'] for l in (L / 'h2026.jsonl').open()}
    S = {}
    for f in sorted(Path(sys.argv[1]).glob('news/*.csv')):
        r = [x['text'] for x in csv.DictReader(f.open(encoding='utf-8-sig')) if han(x['text']) >= 400]; rng.shuffle(r); S['CReD ' + f.stem.split('_')[-1]] = r[:400]
    q = [x for x in rd('qq.jsonl') + rd('qq2.jsonl') if x['id'] not in used and han(x['text']) >= 600]; ne = rd('ne.jsonl')
    S['腾讯 专业媒体'] = [x['text'] for x in q if x['source'] in src]; S['腾讯 其他账号'] = [x['text'] for x in q if x['source'] not in src]
    for g in ('推广软文', '通稿快讯', '采访报道', '评论分析', '其他'): S['腾讯 ' + g] = [x['text'] for x in q if x.get('体裁') == g]
    S['网易 正规媒体'] = [x['text'] for x in ne]
    w = {'作者': [], 'AI': []}
    for e, v in (json.loads(Path(sys.argv[2]).read_text()) if len(sys.argv) > 2 else {}).items():
        for k in w:
            t = [s for s, a, _ in v['句'] if a == k]; b = ''
            for s in t:
                b += s
                if han(b) >= 500: w[k].append(b); b = ''
    S['你写的句子（每 500 字一段）'], S['AI 替你写的句子（每 500 字一段）'] = w['作者'], w['AI']
    with ProcessPoolExecutor(6) as ex: V = {k: list(ex.map(z, t, chunksize=20)) for k, t in S.items() if t}
    line = D['真人分数'][98]; h = V['CReD human']; hq = sorted(h)[int(.98 * len(h))]
    print('C-ReD 新闻（≥400 字）：真人', len(h), '篇'); 
    for k, v in V.items():
        if k.startswith('CReD') and k != 'CReD human': print(f'  {k[5:]:<18} AUC {auc(v, h):.3f}  误判 2% 时抓出 {sum(x > hq for x in v) / len(v):.0%}  （{len(v)} 篇）')
    print('网上现成的稿子：分数落在 2026 年真人稿的第几百分位（中位数），以及超过真人 98% 线的比例')
    for k, v in V.items():
        if not k.startswith('CReD'): print(f'  {k:<22} 中位 {pct(st.median(v), D["真人分数"]):>3}  超线 {sum(x > line for x in v) / len(v):>4.0%}  （{len(v)} 篇）')
    if w['作者']: print('你写的 对 AI 替你写的：AUC %.3f' % auc(V['AI 替你写的句子（每 500 字一段）'], V['你写的句子（每 500 字一段）']))
    T = sorted(((z(x['text']), x) for x in q), key=lambda a: -a[0]); print('腾讯里 AI 味最重的 12 篇'); [print(f'  {pct(a, D["真人分数"])}  {x["source"]}｜{x["title"][:40]}') for a, x in T[:12]]
    print('最轻的 6 篇'); [print(f'  {pct(a, D["真人分数"])}  {x["source"]}｜{x["title"][:40]}') for a, x in T[-6:]]
if __name__ == '__main__': main()
