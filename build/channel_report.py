"""通道对照的结论：订阅减 API 的成对差，和 API 自己两次的差比。"""
import json, random, statistics as st, sys
from collections import defaultdict
from pathlib import Path
R = Path(__file__).resolve().parent.parent; sys.path[:0] = [str(R)]
from aiwei import D, score; from feats import feats, han
X = [json.loads(l) for l in open(R / '_local/eval/通道对照.jsonl')]; P = defaultdict(dict)
for x in X: z, f, s = score(x['text']); f['总分'] = z; f['字数'] = han(s); P[(x['m'], x['题'])][x['臂']] = f
K = ['总分', '字数', 'AI高频词', '句长起伏', '不是A而是B', '破折号', '宣告式冒号', '引号强调', '三连并列', '词_就', '词_其实', '词_但是不过', '词_因为所以', '用词不重复', '小标题', '句长', '段长']
def boot(d, r=random.Random(0)): b = sorted(st.mean(r.choices(d, k=len(d))) for _ in range(2000)); return b[50], b[1949]
for m in sorted({m for m, _ in P}):
    V = [v for (a, _), v in P.items() if a == m]; a = [(v['API1'], v['订阅']) for v in V if 'API1' in v and '订阅' in v]; n = [(v['API1'], v['API2']) for v in V if 'API1' in v and 'API2' in v]
    if len(a) < 5: print('##', m, '对数不够', len(a)); continue
    print(f'## {m}  订阅对 API {len(a)} 对，API 对 API {len(n)} 对\n   {"":<8}{"API":>8}{"订阅":>8}{"差":>8}   95% 区间            API 自己两次的差')
    for k in K:
        d = [s[k] - p[k] for p, s in a]; lo, hi = boot(d); e = [q[k] - p[k] for p, q in n]; print(f"   {k:<8}{st.mean(p[k] for p, _ in a):8.2f}{st.mean(s[k] for _, s in a):8.2f}{st.mean(d):+8.2f}   [{lo:+.2f}, {hi:+.2f}] {'★' if lo > 0 or hi < 0 else ' '}  " + (f'{st.mean(e):+.2f}' if e else ''))
