"""导出 Hugging Face 评测集：AI 稿放全文（和真人稿同一种排版，见 rebuild.py 的 norm），真人稿只放链接和指纹，洗稿和照抄太多的 AI 稿只放条目。写到 _local/hf/repo/。
用法：python3 build/hf_export.py"""
import json, re, shutil, sys
from collections import Counter
from pathlib import Path
R = Path(__file__).resolve().parent.parent; sys.path[:0] = [str(R), str(R / 'build'), str(R / 'build/hf')]
from hf_items import copied, items, why as reason; from feats import han; from rebuild import digest, norm
O = R / '_local/hf/repo'; O.mkdir(parents=True, exist_ok=True); [shutil.copy(R / 'build/hf' / f, O) for f in ('rebuild.py', 'evaluate.py')]
WB = {x['id']: re.sub(r'\D', '', x['date'])[:6] for x in map(json.loads, open(R / '_local/raw/wb.jsonl'))}
def origin(s): return ('qq', 'https://new.qq.com/rain/a/' + s) if re.match(r'20\d{6}A', s) else ('netease', s) if '163.com' in s else ('news2016zh', s) if not s.startswith('http') else ('archive', f'https://web.archive.org/web/{WB[s]}id_/{s}') if re.search('huxiu|ifanr|geekpark|leiphone', s) else ('paper', s)
H, A, W, hid = [], [], [], {}
for x in items():
    if not x['label']: k, u = origin(x['src']); hid[x['src']] = x['id']; H.append(dict(id=x['id'], split=x['split'], label=0, origin=k, ref=u, chars=han(x['text']), sha1=digest(x['text'])))
for x in items():
    if x['label']:
        p, m = copied(x['text'], x['ref']); b = dict(id=x['id'], split=x['split'], label=1, model=x['model'], style=x['style'], prompt=x['prompt'], human_id=hid[x['src']], chars=han(x['text']), copied=p)
        why = reason(x)
        if why: W.append({**b, 'reason': why})
        else: t = norm(x['text']); A.append({**b, 'chars': han(t), 'text': t})
for f, L in (('human.jsonl', H), ('ai.jsonl', A), ('withheld.jsonl', W)): (O / f).write_text(''.join(json.dumps(x, ensure_ascii=False) + '\n' for x in L)); print(f, len(L), dict(Counter((x['split'], x.get('reason') or x.get('origin') or x.get('style')) for x in L)))
