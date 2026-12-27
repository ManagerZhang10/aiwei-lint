"""留出检验，分年份各比各的。每组题目分两半，真人池分三份（挖词 / 定线 / 测误判），互不重叠。
用法：uv run --with jieba --with scikit-learn python build/evalu.py <组名=真人池.jsonl=成对目录>..."""
import json, math, random, re, sys
from collections import defaultdict
from pathlib import Path
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
R = Path(__file__).resolve().parent.parent; sys.path[:0] = [str(R), str(R / 'build')]
from feats import feats, clean, body, han; from mine import mine, load, tri
USE = ['用词不重复', '小句长起伏', '句长起伏', '短句占比', '不是A而是B', '宣告式冒号', '分号', '破折号', '三连并列', '不仅还更', '这意味着', '真正的关键', '引号强调', '从A到B',
       '词_我我们', '词_目前', '词_其实', '词_但是不过', '词_因为所以', '词_比较', '词_进行', '词_了', '词_就', '在背景下', '背后', '当字开头', '对冲词']
def words(K): return [(w, min(3.0, math.log(r))) for w, r, *_ in K]
def lex(t, W):
    s = '\n'.join(body(clean(t))); n = max(1, han(s)) / 1000; return sum(v * min(3, s.count(w)) for w, v in W if w in s) / n
from functools import lru_cache
feats = lru_cache(None)(feats)
def vec(t, W): f = feats(t); return [min(f[k], 60) for k in USE] + [math.sqrt(lex(t, W))]
def cut(t, n):
    o, k = [], 0
    for s in re.split(r'(?<=[。！？\n])', t):
        o.append(s); k += han(s)
        if k >= n: break
    return ''.join(o)
class M:
    """先按年份减掉当年真人的平均水平，再学人和 AI 的差别；年代带来的变化进不来。"""
    def __init__(s, X, Y, T):
        X, Y, T = np.array(X), np.array(Y), np.array(T); s.y = {}
        for t in set(T): s.ref(t, X[(T == t) & (Y == 0)])
        n = {(t, k): max(1, ((T == t) & (Y == k)).sum()) for t in s.y for k in (0, 1)}      # 每个年份、每一侧总分量相等
        s.c = LogisticRegression(C=.02, max_iter=3000).fit(s.norm(X, T), Y, sample_weight=[len(Y) / 2 / len(s.y) / n[(t, k)] for t, k in zip(T, Y)])
    def ref(s, t, H): H = np.array(H); s.y[t] = (H.mean(0), H.std(0) + .15 * np.abs(H.mean(0)) + 1e-3)
    def norm(s, X, T): return np.clip([(x - s.y[t][0]) / s.y[t][1] for x, t in zip(X, T)], -4, 4)
    def __call__(s, X, t): return s.c.decision_function(s.norm(np.array(X), [t] * len(X)))
def run(G, name, skip=None, n=None, only=None, test=None):
    """skip：训练里不许出现的模型，测试只看它；only：只拿这些年份学；test：只考这些年份"""
    q = (lambda t: cut(t, n)) if n else (lambda t: t); ys = only or list(G)
    W = words(mine({y: ([x['text'] for x in G[y][0]], [tri(x) for x in G[y][3]]) for y in ys}, skip)); X, Y, T = [], [], []
    for y in ys:
        for t in [x['人']['text'] for x in G[y][3]] + [x['text'] for x in G[y][0][:200]]: X.append(vec(q(t), W)); Y.append(0); T.append(y)
        for x in G[y][3]:
            for m, v in x['AI'].items():
                if not (skip and skip in m): X.append(vec(q(v['text']), W)); Y.append(1); T.append(y)
    f = M(X, Y, T); r = [f'{name:<20}']
    for y in test or list(G):       # 每个年份用当年真人稿定线
        cal = [vec(q(x['text']), W) for x in G[y][1]]
        if y not in f.y: f.ref(y, cal)
        line = np.quantile(f(cal, y), .98); neg = f([vec(q(x['text']), W) for x in G[y][2]] + [vec(q(x['人']['text']), W) for x in G[y][4]], y)
        pos = [vec(q(v['text']), W) for x in G[y][4] for m, v in x['AI'].items() if not skip or skip in m]; pos = f(pos, y) if pos else []
        if len(pos): r.append(f'{y}: AUC {roc_auc_score([0] * len(neg) + [1] * len(pos), np.r_[neg, pos]):.3f} 抓出 {np.mean(pos > line):4.0%}/{len(pos)} 误判 {np.mean(neg > line):4.1%}/{len(neg)}')
    print('  '.join(r), flush=True); return f, W
def split(g, seed=0):
    r = random.Random(seed); o = {}
    for y, (p, P) in g.items(): p, P = p[:], P[:]; r.shuffle(p); r.shuffle(P); h = len(P) // 2; o[y] = (p[::3], p[1::3], p[2::3], P[:h], P[h:])
    return o
if __name__ == '__main__':
    g = load(sys.argv[1:]); G = split(g); print({y: (len(p), len(P)) for y, (p, P) in g.items()}); ys = list(G); J = [('全部年份一起学', {})]
    J += [('拿往年学、考 ' + ys[-1], dict(only=ys[:-1], test=ys[-1:]))] if len(ys) > 1 else []
    J += [('没见过 ' + m.split('/')[1][:12], dict(skip=m)) for m in sorted({m for _, P in g.values() for x in P for m in x['AI']})] + [(f'只看前 {n} 字', dict(n=n)) for n in (200, 400, 800)]
    for a, k in J: run(G, a, **k)
