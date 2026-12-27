"""官媒和讲话的检验：同一来源，ChatGPT 之前的稿 对 2025～2026 年的稿。用法：python3 build/official.py"""
import json, statistics as st, sys
from collections import defaultdict
from pathlib import Path
R = Path(__file__).resolve().parent.parent; sys.path[:0] = [str(R), str(R / 'build')]
from aiwei import D, pct, score; from bench import auc; from robust import parts
def rows():
    T = [json.loads(l) for l in open(R / '_local/raw/gov_train.jsonl')] if '--半' in sys.argv else []; half = {x['id'] for x in T}; seen = {x['text'][:200] for x in T}      # --半：只考没进过训练、也没用来挑特征的那一半
    for f in sorted((R / '_local/raw/gov').glob('*.jsonl')):      # 都没进训练
        for x in map(json.loads, f.open()):
            if '马化腾' in x['title'] or x['id'] in half or x['text'][:200] in seen: continue      # 繁体转载、重复稿
            seen.add(x['text'][:200])
            yield x.get('类') or x['source'], '老' if x['期'] in ('2019', '2021', '2019-2021') else '新', x
if __name__ == '__main__':
    G = defaultdict(list); E = [x for x in map(json.loads, open(R / '_local/eval/评测集.jsonl')) if x['组'] == '2026']; H = [score(x['text'])[0] for x in E if x['标签'] == '真人']; A = [score(x['text'])[0] for x in E if x['标签'] == 'AI']; line = sorted(H)[int(.95 * len(H))]
    for s, t, x in rows(): G[(s, t)].append((score(x['text'])[0], x))
    print(f'参照：2026 年媒体真人稿 中位 {st.median(H):+.2f}，AI 稿 中位 {st.median(A):+.2f}，5% 线 {line:+.2f}\n{"来源":<10}{"老稿中位":>8}{"新稿中位":>8}  老稿超线    新稿超线    新比老高的概率')
    for s in dict.fromkeys(k for k, _ in G):
        o, n = [z for z, _ in G[(s, '老')]], [z for z, _ in G[(s, '新')]]; c = lambda v: f'{sum(z > line for z in v)}/{len(v)}'
        print(f'{s:<10}{st.median(o) if o else float("nan"):>+8.2f}{st.median(n) if n else float("nan"):>+8.2f}  {c(o):>8}  {c(n):>8}   ' + (f'{auc(n, o):.2f}' if o and n else ''))
    P = lambda t: [parts(x['text']) for (s, k), v in G.items() if k == t and s not in ('演讲采访', '外交部现场问答') for _, x in v]; o, n = P('老'), P('新'); h = [parts(x['text']) for x in E if x['标签'] == '真人']
    print('官媒老稿比 2026 媒体真人稿，哪几项把分数往上推（正数是误伤）'); d = sorted(((st.mean(p[k] for p in o) - st.mean(p[k] for p in h), k) for k in o[0]), reverse=True); print('  推高', [(k, round(v, 2)) for v, k in d[:6]]); print('  拉低', [(k, round(v, 2)) for v, k in d[-5:]])
    print('官媒新稿比老稿，变化最大的几项'); d = sorted(((st.mean(p[k] for p in n) - st.mean(p[k] for p in o), k) for k in o[0]), key=lambda a: -abs(a[0])); print('  ', [(k, round(v, 2)) for v, k in d[:7]])
    print('新稿里分数最高的'); [print(f'  {pct(z, D["真人分数"])} {s}｜{x["title"][:40]}｜{x.get("date", "")}') for z, s, x in sorted(((z, s, x) for (s, k), v in G.items() if k == '新' for z, x in v), key=lambda a: -a[0])[:10]]
