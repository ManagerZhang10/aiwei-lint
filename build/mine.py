"""挖 AI 爱用的词和短语，分年份各比各的。
同一年的 AI 稿比同一年的真人稿；原文或写稿资料里已有的词（RSI、赛道这类术语）不算 AI 的毛病；最后一个组是当年，由它说了算：词必须在当年偏多才收。
老年份的真人稿一定是真人写的，但 AI 稿是今天的模型补写的，带着今天的说法，所以只当旁证：不许反着来。
用法：uv run --with jieba python build/mine.py <词表输出.json> <组名=真人池.jsonl=成对目录>..."""
import json, math, re, sys, logging
from collections import Counter, defaultdict
from pathlib import Path
import jieba; jieba.setLogLevel(logging.ERROR)
from concurrent.futures import ProcessPoolExecutor
def grams(t):
    o = set()
    for s in re.split(r'[^\u4e00-\u9fff]+', t):
        w = jieba.lcut(s)
        for n in (1, 2, 3):
            for i in range(len(w) - n + 1):
                g = ''.join(w[i:i + n])
                if 2 <= len(g) <= 8: o.add(g)
    return o
def han(t): return len(re.findall(r'[\u4e00-\u9fff]', t))
GR = {}
def fill(texts):
    t = list({x for x in texts if x not in GR})
    if t:
        with ProcessPoolExecutor(6) as ex: GR.update(zip(t, ex.map(grams, t, chunksize=16)))
DROP = set((Path(__file__).resolve().parent / '剔除词.txt').read_text().split())      # 切词切出来的碎片和题材词，人工挑出
def mine(groups, skip=None, top=300):
    """groups：{年份组: (真人池正文列表, [(真人正文, 资料文本, {模型: AI正文})])}"""
    H, A, Nh, Na, Mo, To = {}, {}, Counter(), Counter(), defaultdict(set), defaultdict(set)
    J = [(t, '人', y, '') for y, (pool, prs) in groups.items() for t in pool + [h for h, _, _ in prs]] + [(t, m, (y, i), h + '\n' + c) for y, (_, prs) in groups.items() for i, (h, c, a) in enumerate(prs) for m, t in a.items() if not (skip and skip in m)]
    fill([x for a in J for x in (a[0], a[3]) if x]); G = [(GR[t] - GR[c] if c else GR[t], han(t), k, i) for t, k, i, c in J]
    return pick(G, groups, top)
def pick(G, groups, top):
    H, A, Nh, Na, Mo, To = {}, {}, Counter(), Counter(), defaultdict(set), defaultdict(set)
    for y in groups: H[y], A[y] = Counter(), Counter()
    for g, n, k, i in G:
        if k == '人': H[i].update(g); Nh[i] += n
        else:
            A[i[0]].update(g); Na[i[0]] += n
            for w in g: Mo[w].add(k); To[w].add(i)
    o = []
    for w in To:
        if w in DROP or len(To[w]) < 6 or len(Mo[w]) < 3: continue
        # 每组各算「AI 每字出现率 / 当年真人每字出现率」，再按信息量合并；至少两组偏多
        num = den = 0; up = {}
        for y in groups:
            c, h = A[y][w], H[y][w]
            if not Na[y] or c + h < 2: continue
            v = 1 / (c + .5) + 1 / (h + .5); lr = math.log(((c + .5) / Na[y]) / ((h + .5) / Nh[y])); num += lr / v; den += 1 / v; up[y] = round(math.exp(lr), 1)
        if not den: continue
        lr, z = num / den, num / math.sqrt(den); main = list(groups)[-1]
        if lr >= math.log(1.8) and z >= 3 and up.get(main, 0) >= 1.6 and A[main][w] >= 4 and min(up.values()) >= .8: o.append((w, round(math.exp(lr), 1), sum(A[y][w] for y in groups), sum(H[y][w] for y in groups), len(Mo[w]), round(z, 1), up))
    o.sort(key=lambda x: (-x[5], x[0])); keep = []
    for x in o:      # 长短语和它的一部分只留更强的那个
        if not any((x[0] in y[0] or y[0] in x[0]) and abs(x[2] - y[2]) <= .35 * max(x[2], y[2]) for y in keep): keep.append(x)
    return keep[:top]
def tri(x): return x['人']['text'], json.dumps(x.get('卡', ''), ensure_ascii=False), {m: v['text'] for m, v in x['AI'].items()}
def load(args):
    """组名=真人池=成对目录 → {组: (池, 成对)}，出过题的真人稿不进池"""
    o = {}; f = Path(__file__).resolve().parent.parent / '_local/eval/不进训练.txt'; ban = set(f.read_text().splitlines()) if f.exists() else set()      # 评测集里的真人稿不许进训练
    for a in args:
        y, f, d = a.split('='); P = [json.loads(p.read_text()) for p in sorted(Path(d).glob('*.json'))]; P = [x for x in P if x['AI']]; ids = {x['人']['id'] for x in P}
        o[y] = ([x for l in open(f) for x in [json.loads(l)] if x['id'] not in ids and x['id'] not in ban], [x for x in P if x['人']['id'] not in ban])
    return o
if __name__ == '__main__':
    G = load(sys.argv[2:]); K = mine({y: ([x['text'] for x in p], [tri(x) for x in P]) for y, (p, P) in G.items()})
    Path(sys.argv[1]).write_text(json.dumps([dict(词=w, 倍数=r, AI篇=c, 真人篇=h, 模型数=m, z=z, 各年=u) for w, r, c, h, m, z, u in K], ensure_ascii=False, indent=0))
    print({y: (len(p), len(P)) for y, (p, P) in G.items()}, '词', len(K)); print('  '.join(f'{w}×{r}' for w, r, *_ in K[:170]))
