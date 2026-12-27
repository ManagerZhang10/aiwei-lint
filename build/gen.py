"""给一批真人稿写同题 AI 稿，存成成对目录。走 OpenRouter，断点续跑，花费封顶。
用法：OPENROUTER_API_KEY=... python3 build/gen.py <真人.jsonl> <成对目录> <训练|锁定> <每题几篇> <美元上限>"""
import hashlib, json, os, re, sys, threading, time, urllib.request
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
R = Path(__file__).resolve().parent.parent; sys.path[:0] = [str(R), str(R / 'build')]
from evalset import ASK, CARD, FAST, LOW, rd; from feats import han
SET = {'训练': {'deepseek/deepseek-v4.1-flash-1214': (FAST, 4), 'moonshotai/kimi-k3.2-flash': ({}, 1), 'openai/gpt-6-luna': (LOW, 4), 'anthropic/claude-haiku-5.5': ({}, 4), 'google/gemini-3.8-flash': (LOW, 1), 'inclusionai/ling-3.1-flash': ({}, 3), 'xiaomi/mimo-v2.6-flash': (FAST, 3), 'stepfun/step-3.7-flash': (LOW, 2)},
       '锁定': {'qwen/qwen3.8-flash': (FAST, 1), 'z-ai/glm-5.3-flash': (LOW, 1), 'minimax/minimax-m3.1-flash': ({}, 1), 'bytedance-seed/seed-2-1-turbo': (FAST, 1), 'tencent/hy4.1-flash': ({}, 1), 'baidu/ernie-5.5-flash-preview': ({}, 1)}}
src, out, kind, per, cap = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], int(sys.argv[4]), float(sys.argv[5]); out.mkdir(parents=True, exist_ok=True); log = out / '花费.jsonl'; lock = threading.Lock(); st = [sum(x['usd'] for x in rd(log))]
W = [m for m, (_, w) in SET[kind].items() for _ in range(w)]; H = lambda s: int(hashlib.sha1(s.encode()).hexdigest(), 16)
def call(m, q, ex):
    err = ''
    for k in range(4):
        if st[0] >= cap: raise RuntimeError('到花费上限')
        try:
            r = json.load(urllib.request.urlopen(urllib.request.Request('https://openrouter.ai/api/v1/chat/completions', json.dumps({'model': m, 'messages': [{'role': 'user', 'content': q}], 'max_tokens': 10000, 'usage': {'include': True}, **ex}).encode(), {'Authorization': 'Bearer ' + os.environ['OPENROUTER_API_KEY'], 'Content-Type': 'application/json'}), timeout=200)); u = (r.get('usage') or {}).get('cost') or 0
            with lock: st[0] += u; log.open('a').write(json.dumps({'model': m, 'usd': u}) + '\n')
            t = r['choices'][0]['message'].get('content') or ''
            if t.strip() and r['choices'][0].get('finish_reason') != 'length': return t
            err = '空或截断'
        except urllib.error.HTTPError as e:
            err = f'{e.code} {e.read()[:120]}'
            if e.code in (400, 401, 402, 403, 404): break
        except (OSError, ValueError, KeyError) as e: err = repr(e)[:100]
        time.sleep(4 * (k + 1))
    raise RuntimeError(f'{m} {err}')
def one(x):
    p = out / (re.sub(r'\W+', '_', x['id'])[-70:] + '.json'); d = json.loads(p.read_text()) if p.exists() else {'人': x, 'AI': {}}; n = 0
    try:
        if '卡' not in d: d['卡'] = json.loads(call('deepseek/deepseek-v4.1-flash-1214', CARD + x['title'] + '\n' + x['text'], {**FAST, 'response_format': {'type': 'json_object'}})); p.write_text(json.dumps(d, ensure_ascii=False))
    except Exception as e: print('卡', repr(e)[:100], flush=True); return 0
    pick, j = list(d['AI']), 0
    while len(pick) < per:
        m = W[H(x['id'] + str(j)) % len(W)]; j += 1
        if m in pick: continue
        pick.append(m); k = list(ASK)[H(x['id'] + m) % 4]
        try:
            t = call(m, ASK[k].replace('{n}', str(round(han(x['text']), -2))).replace('{c}', json.dumps(d['卡'], ensure_ascii=False, indent=1)).replace('{t}', x['title'] + '\n' + x['text']), SET[kind][m][0])
            if han(t) >= 350: d['AI'][m] = {'问法': k, 'text': t}; p.write_text(json.dumps(d, ensure_ascii=False)); n += 1
        except Exception as e: print(repr(e)[:150], flush=True)
    return n
L = rd(src)
with ThreadPoolExecutor(20) as ex: n = sum(ex.map(one, L))
print(kind, '题', len(L), '新写', n, f'花费 ${st[0]:.2f}', Counter(m.split('/')[1] for q in out.glob('*.json') for m in json.loads(q.read_text())['AI']))
