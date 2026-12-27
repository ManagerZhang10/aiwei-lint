"""给照抄太多、不能公开的 AI 稿补写一版：同题、同模型、同写法，只多一句「不要照抄」。断点续跑。
用法：OPENROUTER_API_KEY=... python3 build/hf_more.py <美元上限>"""
import json, os, sys, threading, time, urllib.error, urllib.request
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
R = Path(__file__).resolve().parent.parent; sys.path[:0] = [str(R), str(R / 'build')]
from evalset import ASK, FAST, LOW; from feats import han; from hf_items import STY, base, clean, rd, why
NO = '\n\n注意：资料里的原句和引语都不要照抄，全部用自己的话说；不要写网址，不要署名。'; CN = {v: k for k, v in STY.items()}; F, LOG = R / '_local/hf/补稿.jsonl', R / '_local/hf/花费.jsonl'
EX = {'deepseek/deepseek-v4.1-flash-1214': FAST, 'openai/gpt-6-luna': LOW, 'google/gemini-3.8-flash': LOW, 'qwen/qwen3.8-flash': FAST, 'z-ai/glm-5.3-flash': LOW, 'bytedance-seed/seed-2-1-turbo': FAST}
cap = float(sys.argv[1]); st = [sum(json.loads(l)['usd'] for l in LOG.open()) if LOG.exists() else 0]; lock = threading.Lock(); res = Counter()
C = {x['id']: x['卡'] for x in rd('eval/卡.jsonl')}; C.update({d['人']['id']: json.dumps(d['卡'], ensure_ascii=False, indent=1) for p in (R / '_local/pairs_lock').glob('*.json') for d in [json.loads(p.read_text())] if '卡' in d})
def call(m, q):
    for k in range(3):
        if st[0] >= cap: raise RuntimeError('到花费上限')
        try:
            r = json.load(urllib.request.urlopen(urllib.request.Request('https://openrouter.ai/api/v1/chat/completions', json.dumps({'model': m, 'messages': [{'role': 'user', 'content': q}], 'max_tokens': 9000, 'usage': {'include': True}, **EX.get(m, {})}).encode(), {'Authorization': 'Bearer ' + os.environ['OPENROUTER_API_KEY'], 'Content-Type': 'application/json'}), timeout=150)); u = (r.get('usage') or {}).get('cost') or 0
            with lock: st[0] += u; LOG.open('a').write(json.dumps({'model': m, 'usd': u}) + '\n')
            t = r['choices'][0]['message'].get('content') or ''
            if r['choices'][0].get('finish_reason') != 'length' and han(t) > 350: return t
        except urllib.error.HTTPError as e:
            if e.code in (400, 401, 402, 403, 404): raise RuntimeError(f'{m} {e.code}')
        except (OSError, ValueError, KeyError): pass
        time.sleep(3 * (k + 1))
    raise RuntimeError(m + ' 没写成')
def one(x):
    c = C.get(x['src'])
    if not c: return '没有资料卡'
    try:
        for k in range(2):
            t = clean(call(x['model'], ASK[CN[x['style']]].replace('{n}', str(round(han(x['ref']), -2))).replace('{c}', c if isinstance(c, str) else json.dumps(c, ensure_ascii=False, indent=1)) + NO)); w = why({**x, 'text': t})
            if not w:
                with lock: F.open('a').write(json.dumps(dict(src=x['src'], model=x['model'], style=x['style'], text=t), ensure_ascii=False) + '\n')
                return '成'
        return '两次都没过：' + w
    except Exception as e: return str(e)[:60]
have = {(x['src'], x['model'], x['style']) for x in map(json.loads, F.open())} if F.exists() else set()
J = [x for x in base() if x['label'] and not any(k in x['model'] for k in ('opus', 'sol')) and (x['src'], x['model'], x['style']) not in have and why(x) == 'copied']; J.sort(key=lambda x: x['split'] != 'unseen_2026')
print('要补', Counter((x['split'], x['model'].split('/')[1]) for x in J), flush=True)
with ThreadPoolExecutor(20) as ex: print(Counter(ex.map(one, J)), f'花费 ${st[0]:.2f}')
