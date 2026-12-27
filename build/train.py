"""出正式参数，写 data/参数.json。设置由 tune.py 选定；只含词表、权重和分位数，不含任何原文。
用法：uv run --with jieba --with scikit-learn python build/train.py <组名=真人池=成对目录[+成对目录]>...（最后一组当对照年份）"""
import json, math, sys
from pathlib import Path
import numpy as np
import tune
from tune import GR, SETS, VOICE, Fit, bod, cols, feats, fill, fold, load, mined, table
from feats import PAT
TOP, F, C = 150, SETS['词表+核心5+人味'], 0.2
def main():
    G = load(sys.argv[1:]); T = table(G); ref = list(G)[-1]; card = {x['人']['id']: x['人']['text'] + '\n' + json.dumps(x.get('卡', ''), ensure_ascii=False) for _, P in G.values() for x in P}
    fill([r[5] for r in T] + list(card.values())); S = [GR[r[5]] - GR[card[r[1]]] if r[2] else GR[r[5]] for r in T]; tune.DATA = (list(G), T, S, [bod(r[5]) for r in T], [feats(r[5]) for r in T]); n = range(len(T))
    K = mined(list(n))[:TOP]; L = np.sqrt(cols(K, n).sum(1)); X = np.zeros(len(T))      # L：正式词表的分；X：交叉方式的分，只用来学权重
    for q in range(5):
        Kq = mined([i for i in n if fold('内' + T[i][1]) != q])[:TOP]; z = [i for i in n if fold('内' + T[i][1]) == q]; X[z] = np.sqrt(cols(Kq, z).sum(1))
    O = np.zeros(len(T))      # 定刻度用的分：每篇都由没见过它的词表和权重来打，不然训练稿会给自己打低分
    for q in range(5):
        a, z = ([i for i in n if (fold('内' + T[i][1]) == q) == b] for b in (False, True)); O[z] = Fit([T[i] for i in a], X[a], F, C).score([T[i] for i in z], X[z])
    f = Fit(T, X, F, C); I = [i for i in n if T[i][0] == ref]; h, a = [i for i in I if not T[i][2]], [i for i in I if T[i][2]]; N = ['AI高频词'] + F; print('刻度 90 分线：自己给自己打', round(float(np.quantile(f.score([T[i] for i in h], L[h]), .9)), 2), '没见过的来打', round(float(np.quantile(O[h], .9)), 2)); V = Fit.raw(T, L, F); w = f.c.coef_[0]
    q = lambda v: [round(float(z), 3) for z in np.quantile(v, np.linspace(0, 1, 101))]
    D = {'说明': {'真人年份': ref.strip('y'), '真人篇数': len(h), 'AI篇数': sum(r[2] for r in T), '模型': sorted({r[3] for r in T if r[2]}), '各组': {y: [len(p) + len(P), sum(len(x['AI']) for x in P)] for y, (p, P) in G.items()}},
         '模型': {'特征': N, '权重': [round(float(z), 4) for z in w], '均值': [round(float(z), 4) for z in f.y[ref][0]], '标准差': [round(float(z), 4) for z in f.y[ref][1]], '下限': [0 if k in VOICE else -4 for k in N], '截距': round(float(f.c.intercept_[0]), 4)},
         '真人分数': q(O[h]), 'AI分数': q(O[a]), '真人分布': {k: q(V[h, j]) for j, k in enumerate(N)}, 'AI中位': {k: round(float(np.median(V[a, j])), 2) for j, k in enumerate(N)},
         '句式': [k for j, k in enumerate(N) if k in PAT and w[j] > .02], '词表': [{'词': x[0], '分': 1, '倍数': x[1], '各年': x[6]} for x in K]}
    (tune.R / 'data').mkdir(exist_ok=True); (tune.R / 'data/参数.json').write_text(json.dumps(D, ensure_ascii=False, indent=1)); print(D['说明']); print(list(zip(N, D['模型']['权重']))); print(' '.join(x[0] for x in K))
if __name__ == '__main__': main()
