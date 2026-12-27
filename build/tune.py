"""只用训练数据挑设置，目标是泛化：每次整家留出一个模型、同时留出五分之一的题，轮着考。
词表分数用交叉方式算（给一篇稿打分时，词表是从别的题里挖的），避免词表给自己的训练稿打高分。
用法：uv run --with jieba --with scikit-learn python build/tune.py <组名=真人池=成对目录[+成对目录]>...（最后一组当年）"""
import hashlib, itertools, json, math, os, pickle, sys, tempfile
from concurrent.futures import ProcessPoolExecutor
from collections import defaultdict
from pathlib import Path
import numpy as np
from sklearn.linear_model import LogisticRegression
R = Path(__file__).resolve().parent.parent; sys.path[:0] = [str(R), str(R / 'build'), str(R / 'build/hf')]
from feats import feats as _f, body, clean, han; from mine import GR, fill, pick; from bench import auc; from rebuild import norm
FC = {}
def feats(t):
    if t not in FC: FC[t] = _f(t)
    return FC[t]
BC = {}
def bod(t):
    if t not in BC: s = '\n'.join(body(clean(t))); BC[t] = (s, max(1, han(s)) / 1000)
    return BC[t]
fold = lambda i, k=5: int(hashlib.sha1(('折' + str(i)).encode()).hexdigest(), 16) % k
def load(args):
    ban = set((R / '_local/eval/不进训练.txt').read_text().splitlines()); G = {}
    for a in args:
        y, f, d = a.split('='); P = [json.loads(p.read_text()) for q in d.split('+') for p in sorted(Path(q).glob('*.json'))]; P = [x for x in P if x['AI'] and x['人']['id'] not in ban]; ids = {x['人']['id'] for x in P}
        for x in P: x['人']['text'] = norm(x['人']['text']); [a.update(text=norm(a['text'])) for a in x['AI'].values()]      # 两边统一排版
        G[y] = ([{**x, 'text': norm(x['text'])} for x in map(json.loads, open(f)) if x['id'] not in ids and x['id'] not in ban], P)
    return G
def table(G):
    """展开成一行一篇：年份、题号、是不是 AI、模型、问法、正文"""
    return [(y, x['id'], 0, '', '', x['text']) for y, (p, _) in G.items() for x in p[:400]] + [r for y, (_, P) in G.items() for x in P for r in [(y, x['人']['id'], 0, '', '', x['人']['text'])] + [(y, x['人']['id'], 1, m, a['问法'], a['text']) for m, a in x['AI'].items()]]
class Fit:
    """按年份标准化后学权重；每个年份、每一侧、每家模型、每种问法总分量相等。"""
    def __init__(s, T, L, F, C):
        X = s.raw(T, L, F); s.F = F; s.y = {}; Y = np.array([r[2] for r in T]); Z = np.array([r[0] for r in T])
        for y in set(Z): h = X[(Z == y) & (Y == 0)]; s.y[y] = (h.mean(0), h.std(0) + .15 * np.abs(h.mean(0)) + 1e-3)
        key = [(r[0], r[2], r[3], r[4] == '洗稿') for r in T]; n = defaultdict(int); [n.__setitem__(k, n[k] + 1) for k in key]; g = defaultdict(int); [g.__setitem__(k[:2], g[k[:2]] + 1) for k in n]
        s.c = LogisticRegression(C=C, max_iter=4000).fit(s.norm(X, Z), Y, sample_weight=np.array([1 / n[k] / g[k[:2]] for k in key]) * len(T) / len(g))
    @staticmethod
    def raw(T, L, F): return np.array([[l] + [min(feats(r[5])[k], 60) for k in F] for r, l in zip(T, L)])
    def norm(s, X, Z): lo = np.array([-4] + [0 if k in VOICE else -4 for k in s.F]); return np.clip([(x - s.y[y][0]) / s.y[y][1] for x, y in zip(X, Z)], lo, 4)      # 人味只加分：低于真人平均的一律当平均
    def score(s, T, L): return s.c.decision_function(s.norm(s.raw(T, L, s.F), [r[0] for r in T]))
F13 = ['不是A而是B', '不仅还更', '这意味着', '真正的关键', '破折号', '分号', '背后', '词_而', '词_进行', '词_被', '句长起伏', '短句占比', '用词不重复']
VOICE = ['词_我我们', '词_其实', '词_就', '词_但是不过']      # 单向：多了算像人，少了不算像 AI
SETS = {'只用词表': [], '词表+节奏': ['句长起伏', '用词不重复'], '词表+核心5': ['不是A而是B', '破折号', '不仅还更', '句长起伏', '用词不重复'], '词表+13': F13, '词表+核心5+人味': ['不是A而是B', '破折号', '不仅还更', '句长起伏', '用词不重复'] + VOICE, '词表+13+人味': F13 + VOICE}
TMP = str(Path(tempfile.gettempdir()) / 'aiwei_tune.pkl'); DATA = None
TOPS, WTS, WAYS, CS = (60, 150, 300, 500), ('等权', '对数'), ('交叉', '直接'), (.02, .2, 1, 5)
if os.environ.get('FINE'): TOPS, WTS, WAYS = (100, 150, 200), ('等权',), ('交叉',)      # 只在选中的设置附近再看一眼
def mined(idx, top=500):
    ys, T, S, B, _ = DATA; return pick([(S[i], han(T[i][5]), T[i][3] if T[i][2] else '人', (T[i][0], T[i][1]) if T[i][2] else T[i][0]) for i in idx], ys, top)
def cols(K, idx):
    """每篇稿里每个词出现几次（封顶 3），按千字折算"""
    B = DATA[3]; return np.array([[min(3, B[i][0].count(w)) / B[i][1] for w, *_ in K] for i in idx])
def run(job):
    global DATA
    if DATA is None: DATA = pickle.load(open(TMP, 'rb'))
    k, ms = job; ys, T, S, B, Fe = DATA; my = ys[-1]; n = len(T); FC.update({T[i][5]: Fe[i] for i in range(n)})
    tr = [i for i in range(n) if fold(T[i][1]) != k and T[i][3] not in ms]; H = [i for i in range(n) if T[i][0] == my and not T[i][2] and fold(T[i][1]) == k]; A = [i for i in range(n) if T[i][0] == my and T[i][3] in ms and fold(T[i][1]) == k]
    K = mined(tr); C1 = cols(K, tr); Ch, Ca = cols(K, H), cols(K, A); inner = []
    for q in range(3):
        a = [i for i in tr if fold('内' + T[i][1], 3) != q]; z = [j for j, i in enumerate(tr) if fold('内' + T[i][1], 3) == q]; Kq = mined(a); inner.append((z, Kq, cols(Kq, [tr[j] for j in z])))
    out = {}; R_ = lambda I: [T[i] for i in I]; w = lambda K, top, wt: np.array([1.0 if wt == '等权' else min(3.0, math.log(x[1])) for x in K[:top]])
    for top, wt in itertools.product(TOPS, WTS):
        sc = lambda C, K: np.sqrt(C[:, :top] @ w(K, top, wt)); lin = sc(C1, K); lcv = np.zeros(len(tr))
        for z, Kq, Cq in inner: lcv[z] = sc(Cq, Kq)
        h, a = sc(Ch, K), sc(Ca, K)
        for way, l in (('交叉', lcv), ('直接', lin)):
            if way not in WAYS: continue
            for (fn, F), C in itertools.product(SETS.items(), CS):
                f = Fit(R_(tr), l, F, C); zh, za = f.score(R_(H), h), f.score(R_(A), a); out[(top, wt, way, fn, C)] = (auc(list(za), list(zh)), float(np.mean(za > np.quantile(zh, .95))))
    return out, len(A), len(H)
def main():
    G = load(sys.argv[1:]); T = table(G); global DATA; card = {x['人']['id']: x['人']['text'] + '\n' + json.dumps(x.get('卡', ''), ensure_ascii=False) for _, P in G.values() for x in P}
    fill([r[5] for r in T] + list(card.values())); S = [GR[r[5]] - GR[card[r[1]]] if r[2] else GR[r[5]] for r in T]; DATA = (list(G), T, S, [bod(r[5]) for r in T], [feats(r[5]) for r in T]); GR.clear()
    M = sorted({r[3] for r in T if r[2] and r[0] == list(G)[-1]}, key=lambda m: hashlib.sha1(m.encode()).hexdigest()); print({y: (len(p), len(P)) for y, (p, P) in G.items()}, 'AI', sum(r[2] for r in T), len(M), '家', flush=True)
    J = [(k, [M[i] for i in range(len(M)) if i % 5 == (k + s) % 5]) for k in range(5) for s in (0, 2)]; pickle.dump(DATA, open(TMP, 'wb')); res = defaultdict(list)      # 十次：每次留出一折题 + 两家模型
    with ProcessPoolExecutor(5) as ex:
        for (k, ms), r in zip(J, ex.map(run, J)):
            print(f'  留出题折 {k}、{"、".join(m.split("/")[1][:14] for m in ms)}：AI {r[1]} 真人 {r[2]}', flush=True)
            for key, v in r[0].items(): res[key].append(v)
    S = sorted(((np.mean([a for a, _ in v]), np.min([a for a, _ in v]), np.std([a for a, _ in v]) / math.sqrt(len(v)), np.mean([t for _, t in v]), k) for k, v in res.items()), reverse=True)
    print('平均AUC 最差一次 标准误 抓出 设置'); [print(f'{a:.3f} {b:.3f} {e:.3f} {t:.0%} {k}') for a, b, e, t, k in S[:12]]
    best = S[0]; ok = [s for s in S if s[0] >= best[0] - best[2]]; simple = min(ok, key=lambda s: (len(SETS[s[4][3]]), s[4][0], s[4][4], s[4][1] != '等权', s[4][2] != '交叉')); print('离最好不到一个标准误里最简单的：', f'{simple[0]:.3f} {simple[1]:.3f} {simple[3]:.0%}', simple[4])
    for i, n in enumerate(('词数', '权重', '词表算法', '特征', 'C')): d = defaultdict(list); [d[k[i]].append(a) for a, _, _, _, k in S]; print(n, {k: round(float(np.mean(v)), 3) for k, v in sorted(d.items(), key=str)})
    Path(TMP).unlink(); (R / '_local/调参.json').write_text(json.dumps([[*map(float, s[:4]), list(s[4])] for s in S], ensure_ascii=False))
if __name__ == '__main__': main()
