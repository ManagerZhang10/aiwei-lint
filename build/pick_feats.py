"""只用训练数据挑特征：各家模型方向一致（差距达到晃动两倍以上的，允许一家例外），而且 AI 和真人的差距大于不同真人来源之间的晃动。用法：python3 build/pick_feats.py"""
import json, statistics as st, sys
from collections import defaultdict
from pathlib import Path
R = Path(__file__).resolve().parent.parent; sys.path[:0] = [str(R), str(R / 'build')]
from feats import feats
src, A = defaultdict(list), defaultdict(list)
ban = set((R / '_local/eval/不进训练.txt').read_text().splitlines())
for f in ('h2026.jsonl', 'gov_train.jsonl'):      # 后者是官媒和现场问答的一半，只用来挑特征，不进训练
    for x in map(json.loads, open(R / '_local/raw' / f)):
        if x['id'] not in ban and x.get('期', '2026') in ('2026', '2025-2026'): src[x.get('outlet') or x.get('类') or x['source']].append(feats(x['text']))
for p in (R / '_local/pairs/y2026').glob('*.json'):
    for m, a in json.loads(p.read_text())['AI'].items(): A[m].append(feats(a['text']))
src = {s: v for s, v in src.items() if len(v) >= 8}; keep = []; print(f'真人来源 {len(src)} 个；特征  真人  AI  差距/晃动  方向一致的模型')
for k in next(iter(A.values()))[0]:
    h = [st.mean(f[k] for f in v) for v in src.values()]; a = {m: st.mean(f[k] for f in v) for m, v in A.items() if len(v) >= 7}; H, B = st.mean(h), st.mean(a.values()); r = abs(B - H) / (st.pstdev(h) or 1e-9); same = sum((v - H) * (B - H) > 0 for v in a.values())
    ok = (r >= 1 and same == len(a) or r >= 2 and same >= len(a) - 1) and k not in ('段长', '段长起伏', '小标题', '数字', '英文词', '句长', '小句长', '逗号', '设问'); keep += [k] if ok else []
    if r >= .7 or ok: print(f'  {k:<9}{H:7.2f}{B:7.2f}   {r:.2f}   {same}/{len(a)} {"留" if ok else ""}')
print('USE =', keep)
