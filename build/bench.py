"""在评测集上打分。用法：python3 build/bench.py [评测集.jsonl]   结果写 评测集/成绩.json"""
import json, sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
R = Path(__file__).resolve().parent.parent; sys.path[:0] = [str(R), str(R / 'build/hf')]; from aiwei import score; from rebuild import norm
def z(t): return score(norm(t))[0]      # 真人稿和 AI 稿先统一排版，免得靠标题、空行这些格式占便宜
def auc(p, n):
    a = sorted([(v, 1) for v in p] + [(v, 0) for v in n]); r = i = 0
    while i < len(a):
        j = i
        while j < len(a) and a[j][0] == a[i][0]: j += 1
        r += sum(y for _, y in a[i:j]) * (i + j + 1) / 2; i = j
    return (r - len(p) * (len(p) + 1) / 2) / len(p) / len(n)
def main():
    X = [json.loads(l) for l in open(sys.argv[1] if len(sys.argv) > 1 else R / '_local/eval/评测集.jsonl')]
    with ProcessPoolExecutor(6) as ex: V = list(ex.map(z, [x['text'] for x in X], chunksize=40))
    H, A = defaultdict(list), defaultdict(list); out = {}
    for x, v in zip(X, V): (H if x['标签'] == '真人' else A)[x['组']].append((v, x))
    line = {}
    def row(k, p, n, g):
        if len(p) < 8: return
        q = line[g]; out[k] = dict(AUC=round(auc(p, n), 3), 抓出=round(sum(v > q for v in p) / len(p), 3), AI篇=len(p), 真人篇=len(n)); print(f"{k:<34} AUC {out[k]['AUC']:.3f}  误判 5% 时抓出 {out[k]['抓出']:.0%}  （AI {len(p)} / 真人 {len(n)}）")
    old = [g for g in H if g.startswith('201')]; H['2014-2021'] = [y for g in old for y in H.pop(g)]; A['2014-2021'] = [y for g in old for y in A.pop(g, [])]
    for g in H: n = sorted(v for v, _ in H[g]); line[g] = n[int(.95 * len(n))]
    for g in H: row(g, [v for v, _ in A[g]], [v for v, _ in H[g]], g)
    g = '2026'; n = [v for v, _ in H[g]]
    for f, name in (('来源', '模型'), ('问法', '写法')):
        for k in sorted({x[f] for _, x in A[g]}): row(f'{g} {name} {k.split("/")[-1]}', [v for v, x in A[g] if x[f] == k], n, g)
    for a, b in ((0, 1000), (1000, 2000), (2000, 9999)): row(f'{g} {a}～{b} 字', [v for v, x in A[g] if a <= x['字数'] < b], [v for v, x in H[g] if a <= x['字数'] < b], g)
    (R / '评测集').mkdir(exist_ok=True); (R / '评测集/成绩.json').write_text(json.dumps(out, ensure_ascii=False, indent=1))
if __name__ == '__main__': main()
