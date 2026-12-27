"""锁定考卷：六家训练里从没出现过的模型，加没用过的媒体稿、官媒稿、老新闻。定稿后才考，不拿它调参数。
用法：python3 build/lock_exam.py [别的参数.json ...]   不带参数就考当前版本"""
import glob, json, statistics as st, sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
R = Path(__file__).resolve().parent.parent; sys.path[:0] = [str(R), str(R / 'build'), str(R / 'build/hf')]
import aiwei; from bench import auc; from rebuild import norm
def z(a):
    if a[0] != z.__dict__.get('p'): aiwei.D = json.loads(Path(a[0]).read_text()); aiwei.W[:] = [(x['词'], x['分']) for x in aiwei.D['词表']]; z.p = a[0]
    return aiwei.score(norm(a[1]))[0]
key = lambda t: ''.join(t.split())[:120]
def main():
    seen = {key(json.loads(p.read_text())['人']['text']) for p in (R / '_local/pairs').glob('*/*.json')}      # 和训练稿正文相同的（同一篇被两处收录）不考
    H = [x for x in map(json.loads, open(R / '_local/raw/seed_lock_h.jsonl')) if key(x['text']) not in seen]; src = {x['id']: x['卷'] for x in H}; A = [(src[d['人']['id']], m.split('/')[1], a['问法'], a['text']) for p in sorted((R / '_local/pairs_lock').glob('*.json')) for d in [json.loads(p.read_text())] if d['人']['id'] in src for m, a in d['AI'].items()]; out = {}
    for f in sys.argv[1:] or [str(R / 'data/参数.json')]:
        with ProcessPoolExecutor(6) as ex: h = list(ex.map(z, [(f, x['text']) for x in H], chunksize=20)); a = list(ex.map(z, [(f, x[3]) for x in A], chunksize=20))
        q = sorted(h)[int(.95 * len(h))]; r = {}; now = [v for v, x in zip(h, H) if x['卷'] != '老新闻']
        def row(k, p, n=h): t = sorted(n)[int(.95 * len(n))]; r[k] = (round(auc(p, n), 3), round(sum(v > t for v in p) / len(p), 2), len(p))
        row('全部', a); row('不含洗稿', [v for v, x in zip(a, A) if x[2] != '洗稿']); row('只比 2026 年真人', [v for v, x in zip(a, A) if x[0] != '老新闻'], now)
        for i in (1, 2, 0):
            for k in sorted({x[i] for x in A}): row(('题材 ' if i == 0 else '') + k, [v for v, x in zip(a, A) if x[i] == k])
        for g in ('媒体', '官媒', '老新闻'): v = [b for b, x in zip(h, H) if x['卷'] == g]; r['误判 ' + g] = (round(sum(b > q for b in v) / len(v), 3), len(v))
        L = json.loads(Path(f).read_text())['真人分数']; r['90 分以上 2026 真人'] = (round(sum(v >= L[90] for v in now) / len(now), 3), len(now)); w = [v for v, x in zip(a, A) if x[0] != '老新闻']; r['90 分以上 AI'] = (round(sum(v >= L[90] for v in w) / len(w), 3), len(w))
        out[Path(f).stem] = r
    if len(sys.argv) == 1: (R / '评测集/锁定成绩.json').write_text(json.dumps({k: list(v) for k, v in r.items()}, ensure_ascii=False, indent=1))
    K = list(next(iter(out.values()))); print(f'真人 {len(H)}，AI {len(A)}\n' + ' ' * 22 + '   '.join(f'{k:<16}' for k in out)); [print(f'{k:<20}' + '   '.join(f'{str(v[k]):<20}' for v in out.values())) for k in K]
if __name__ == '__main__': main()
