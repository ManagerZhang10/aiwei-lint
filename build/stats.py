"""成对统计：同一题，AI 稿比真人稿多还是少。Cliff's δ（成对符号版）：AI 更多的比例减去更少的比例。
用法：python3 stats.py <成对目录...>   结果写 data/统计.json"""
import json, sys
from collections import defaultdict
from pathlib import Path
R = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(R)); from feats import feats
D = defaultdict(lambda: defaultdict(list)); H = defaultdict(list); A = defaultdict(lambda: defaultdict(list)); N = defaultdict(int); NP = {'段长', '段长起伏', '小标题'}
for d in sys.argv[1:]:
    g = Path(d).name
    for p in sorted(Path(d).glob('*.json')):
        x = json.loads(p.read_text()); h = feats(x['人']['text'])
        for m, a in x['AI'].items():
            f = feats(a['text']); N[(g, m)] += 1
            for k in f:
                if g == 'n2016' and k in NP: continue
                s = (f[k] > h[k]) - (f[k] < h[k]); D[k][m].append(s); D[k]['语料:' + g].append(s); D[k]['问法:' + a['问法']].append(s); A[k][m].append(f[k])
        for k in h:
            if not (g == 'n2016' and k in NP): H[k].append(h[k])
mean = lambda x: sum(x) / len(x) if x else 0
M = sorted({m for _, m in N}); out = {}
for k, v in D.items():
    dm = {m: round(mean(v[m]), 2) for m in M}; al = mean(list(dm.values()))
    out[k] = {'真人': round(mean(H[k]), 2), 'AI': round(mean([mean(A[k][m]) for m in M]), 2), 'δ均': round(al, 2), '各家': dm, '分组': {q: round(mean(z), 2) for q, z in v.items() if ':' in q}, '同向': all(z * al > 0 for z in dm.values())}
o = dict(sorted(out.items(), key=lambda z: -abs(z[1]['δ均']))); (R / 'data').mkdir(exist_ok=True)
(R / 'data/统计.json').write_text(json.dumps({'篇数': {f'{g}/{m}': n for (g, m), n in N.items()}, '特征': o}, ensure_ascii=False, indent=1))
print({f'{g}/{m.split("/")[1][:8]}': n for (g, m), n in N.items()})
print(f"{'特征':<10}{'真人':>8}{'AI':>8}{'δ':>7} 同向 " + ' '.join(m.split('/')[1][:8] for m in M) + ' | 分组')
for k, z in o.items(): print(f"{k:<10}{z['真人']:>8}{z['AI']:>8}{z['δ均']:>7} {'是' if z['同向'] else '  '} " + ' '.join(f'{z["各家"][m]:>7}' for m in M) + ' | ' + ' '.join(f'{q[3:7]}{w}' for q, w in z['分组'].items()))
