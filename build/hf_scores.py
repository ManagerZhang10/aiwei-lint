"""用我们自己的工具和一条最笨的规则给评测集打分，再把所有检测器的成绩汇成一张表。用法：python3 build/hf_scores.py"""
import json, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
R = Path(__file__).resolve().parent.parent; sys.path[:0] = [str(R), str(R / 'build'), str(R / 'build/hf')]
from aiwei import score; from evaluate import table; from feats import feats; from hf_items import items; from rebuild import norm
def f(x): t = norm(x['text']); return x['id'], score(t)[0], feats(t)['不是A而是B']
def main():
    with ProcessPoolExecutor(6) as ex: Z = list(ex.map(f, items(), chunksize=30))
    D = R / '_local/hf'; (D / '分数_aiwei.json').write_text(json.dumps({i: a for i, a, _ in Z})); (D / '分数_rule.json').write_text(json.dumps({i: b for i, _, b in Z})); o = {}
    for p in sorted(D.glob('分数_*.json')): o[p.stem[3:]] = table(json.loads(p.read_text()))
    (D / 'repo/leaderboard.json').write_text(json.dumps(o, ensure_ascii=False, indent=1))
    K = list(next(iter(o.values()))); print(f"{'':<22}" + ''.join(f'{n:>15}' for n in o)); [print(f'{k:<22}' + ''.join(f"{v[k]['auc']:>9.3f}/{v[k]['tpr5']:>4.0%} " for v in o.values()) + f" {o['aiwei'][k]['ai']}:{o['aiwei'][k]['human']}") for k in K]
if __name__ == '__main__': main()
