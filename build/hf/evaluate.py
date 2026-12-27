"""Score a detector. 给检测器打成绩，只用标准库。

python3 evaluate.py scores.json     # {"id": score, ...}, higher = more likely AI / 越高越像 AI
"""
import json, sys
from bisect import bisect_left, bisect_right
from pathlib import Path
HERE = Path(__file__).resolve().parent; rd = lambda f: [json.loads(l) for l in (HERE / f).open()]
def auc(p, n): n = sorted(n); return sum(bisect_left(n, v) + bisect_right(n, v) for v in p) / 2 / len(p) / len(n)
def tpr(p, n, fpr=.05): t = sorted(n)[min(len(n) - 1, int((1 - fpr) * len(n)))]; return sum(v > t for v in p) / len(p)
def table(S):
    H, A = rd('human.jsonl'), rd('ai.jsonl'); o = {}
    for s in ('unseen_2026', 'test_2026', 'test_old'):
        n = [S[x['id']] for x in H if x['split'] == s and x['id'] in S]
        for y in ('all', 'news', 'blog', 'natural'):
            p = [S[x['id']] for x in A if x['split'] == s and y in ('all', x['style']) and x['id'] in S]
            if p and n: o[f'{s}/{y}'] = dict(auc=round(auc(p, n), 3), tpr5=round(tpr(p, n), 3), ai=len(p), human=len(n))
    return o
if __name__ == '__main__':
    S = json.load(open(sys.argv[1])); need = [x['id'] for f in ('human.jsonl', 'ai.jsonl') for x in rd(f)]; miss = sum(i not in S for i in need)
    if miss: print(f'! {miss} of {len(need)} items have no score and are left out')
    print(f"{'split/style':<22}{'AUC':>7}{'TPR@5%FPR':>11}{'AI':>6}{'human':>7}")
    for k, v in table(S).items(): print(f"{k:<22}{v['auc']:>7.3f}{v['tpr5']:>11.1%}{v['ai']:>6}{v['human']:>7}")
