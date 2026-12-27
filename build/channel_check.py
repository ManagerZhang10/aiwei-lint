"""订阅命令行写的稿和 API 写的稿是不是一回事。同题同提示词：API 一篇、API 再写一篇（看自然波动）、订阅一篇。
用法：OPENROUTER_API_KEY=... python3 build/channel_check.py"""
import json, os, random, sys, tempfile, threading, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
R = Path(__file__).resolve().parent.parent; sys.path[:0] = [str(R), str(R / 'build')]
from evalset import ASK, E, LOW, cli, rd; from feats import han
M = {'claude-haiku-5-5': ('anthropic/claude-haiku-5.5', {}, 20, 2), 'gpt-6-luna': ('openai/gpt-6-luna', LOW, 20, 2), 'gpt-6.2-sol': ('openai/gpt-6.2-sol', LOW, 14, 1), 'claude-opus-5-6': ('anthropic/claude-opus-5.6', {}, 8, 1)}
T = tempfile.mkdtemp(); env = {k: v for k, v in os.environ.items() if not k.startswith(('ANTHROPIC_', 'OPENAI_', 'CLAUDE'))}; lock = threading.Lock(); out = E / '通道对照.jsonl'
def api(m, ex, q):
    b = {'model': m, 'messages': [{'role': 'user', 'content': q}], 'max_tokens': 9000, 'usage': {'include': True}, **ex}
    r = json.load(urllib.request.urlopen(urllib.request.Request('https://openrouter.ai/api/v1/chat/completions', json.dumps(b).encode(), {'Authorization': 'Bearer ' + os.environ['OPENROUTER_API_KEY'], 'Content-Type': 'application/json'}), timeout=240))
    with lock: (E / '花费.jsonl').open('a').write(json.dumps({'model': m, 'usd': (r.get('usage') or {}).get('cost') or 0, '用': '通道对照'}) + '\n')
    return r['choices'][0]['message']['content']
H = {x['id']: x for x in rd(E / '真人.jsonl')}; C = {x['id']: x['卡'] for x in rd(E / '卡.jsonl')}; ids = [i for i in C if i in H and H[i]['组'] == '2026']; random.Random(21).shuffle(ids); have = {(x['题'], x['m'], x['臂']) for x in rd(out)}; J = []
for m, (a, ex, n, k) in M.items():
    for i, d in enumerate(ids[:n]): J += [(d, m, arm, list(ASK)[i % 4]) for arm in ['API1', 'API2'][:k] + ['订阅']]
sem = {'claude': threading.Semaphore(7), 'gpt-6': threading.Semaphore(8), 'API': threading.Semaphore(4)}
def one(j):
    d, m, arm, k = j
    if (d, m, arm) in have: return
    x = H[d]; q = ASK[k].replace('{n}', str(round(han(x['text']), -2))).replace('{c}', C[d]).replace('{t}', x['title'] + '\n' + x['text'])
    try:
        with sem['API' if arm != '订阅' else m[:6] if m[0] == 'c' else 'gpt-6']: t = api(M[m][0], M[m][1], q) if arm != '订阅' else cli(m, q, T, env)
        if han(t) < 300: raise RuntimeError('太短 ' + t[:60])
        with lock: out.open('a').write(json.dumps({'题': d, 'm': m, '臂': arm, '问法': k, 'text': t}, ensure_ascii=False) + '\n')
    except Exception as e: print(m, arm, repr(e)[:120], flush=True)
J.sort(key=lambda j: j[2] != '订阅')
with ThreadPoolExecutor(35) as ex: list(ex.map(one, J))
print(len(rd(out)), '/', len(J))
