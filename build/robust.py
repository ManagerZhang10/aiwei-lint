"""查特征靠不靠得住：拿掉某一项成绩掉多少；它在不同来源的真人稿之间晃多大。
用法：uv run --with jieba --with scikit-learn python build/robust.py"""
import json, statistics as st, sys
from collections import defaultdict
from pathlib import Path
R = Path(__file__).resolve().parent.parent; sys.path[:0] = [str(R), str(R / 'build')]
from aiwei import D, score; from bench import auc
m = D['模型']; K = m['特征']
def parts(t):
    z, f, s = score(t); return {k: w * max(-4, min(4, (min(f[k], 60) - a) / d)) for k, w, a, d in zip(K, m['权重'], m['均值'], m['标准差'])}
def main():
    X = [x for x in map(json.loads, open(R / '_local/eval/评测集.jsonl')) if x['组'] == '2026']
    V = [(x, parts(x['text'])) for x in X]; A = [p for x, p in V if x['标签'] == 'AI']; H = [(x, p) for x, p in V if x['标签'] == '真人']; tot = lambda p, no=(): sum(v for k, v in p.items() if k not in no)
    full = auc([tot(p) for p in A], [tot(p) for _, p in H]); src = defaultdict(list); [src[x['来源']].append(p) for x, p in H]; big = {s: v for s, v in src.items() if len(v) >= 8}
    print(f'全部特征 AUC {full:.3f}\n{"特征":<10}单看AUC  拿掉后   来源之间晃动/AI与真人差距')
    for k in sorted(K, key=lambda k: -abs(m['权重'][K.index(k)])):
        a, h = [p[k] for p in A], [p[k] for _, p in H]; gap = st.mean(a) - st.mean(h); sp = st.pstdev([st.mean(p[k] for p in v) for v in big.values()])
        print(f'{k:<10}{auc(a, h):.3f}  {auc([tot(p, (k,)) for p in A], [tot(p, (k,)) for _, p in H]) - full:+.3f}   {sp / abs(gap) if abs(gap) > .02 else float("nan"):.2f}')
    q = sorted(tot(p) for _, p in H)[int(.95 * len(H))]; print('各来源真人稿：中位分、超过 5% 线的篇数')
    for s, v in sorted(big.items(), key=lambda a: -st.median(tot(p) for p in a[1])): z = [tot(p) for p in v]; print(f'  {s:<10}{st.median(z):+.2f}  {sum(a > q for a in z)}/{len(z)}')
if __name__ == '__main__': main()
