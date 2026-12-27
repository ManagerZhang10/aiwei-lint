"""用全部数据出正式参数，写 data/参数.json。只含词表、权重和分位数，不含任何原文。
用法：uv run --with jieba --with scikit-learn python build/train.py <组名=真人池.jsonl=成对目录>...（最后一组当对照年份）"""
import json, statistics as st, sys
from pathlib import Path
import numpy as np
from evalu import M, USE, load, mine, tri, vec, words
from feats import PAT
def main():
    g = load(sys.argv[1:]); K = mine({y: ([x['text'] for x in p], [tri(x) for x in P]) for y, (p, P) in g.items()}); W = words(K); X, Y, T = [], [], []
    for y, (p, P) in g.items():
        for t in [x['人']['text'] for x in P] + [x['text'] for x in p[:300]]: X.append(vec(t, W)); Y.append(0); T.append(y)
        for x in P:
            for v in x['AI'].values(): X.append(vec(v['text'], W)); Y.append(1); T.append(y)
    f = M(X, Y, T); X, Y, T = np.array(X), np.array(Y), np.array(T); ref = list(g)[-1]; s = f(X, ref); h, a = (T == ref) & (Y == 0), (T == ref) & (Y == 1); N = USE + ['AI高频词']; w = f.c.coef_[0]
    q = lambda v: [round(float(z), 3) for z in np.quantile(v, np.linspace(0, 1, 101))]
    D = {'说明': {'真人年份': ref.strip('y'), '真人篇数': int(h.sum()), 'AI篇数': int((Y == 1).sum()), '模型': sorted({m for _, P in g.values() for x in P for m in x['AI']}), '各组': {y: [len(p) + len(P), sum(len(x['AI']) for x in P)] for y, (p, P) in g.items()}},
         '模型': {'特征': N, '权重': [round(float(z), 4) for z in w], '均值': [round(float(z), 4) for z in f.y[ref][0]], '标准差': [round(float(z), 4) for z in f.y[ref][1]], '截距': round(float(f.c.intercept_[0]), 4)},
         '真人分数': q(s[h]), 'AI分数': q(s[a]), '真人分布': {k: q(X[h, i]) for i, k in enumerate(N)}, 'AI中位': {k: round(float(np.median(X[a, i])), 2) for i, k in enumerate(N)},
         '句式': [k for i, k in enumerate(N) if k in PAT and w[i] > .05], '词表': [{'词': x[0], '分': round(v, 2), '倍数': x[1], '各年': x[6]} for x, (_, v) in zip(K, W)]}
    (Path(__file__).resolve().parent.parent / 'data').mkdir(exist_ok=True); (Path(__file__).resolve().parent.parent / 'data/参数.json').write_text(json.dumps(D, ensure_ascii=False, indent=1))
    print(D['说明'], '词', len(K)); print(sorted(zip(N, D['模型']['权重']), key=lambda z: -abs(z[1])))
if __name__ == '__main__': main()
