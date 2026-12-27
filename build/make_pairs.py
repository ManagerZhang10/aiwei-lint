"""成对语料：从真人稿抽事实卡，再让几家模型写同一题。走 OpenRouter（环境变量 OPENROUTER_API_KEY），断点续跑，花费封顶。
用法：python3 make_pairs.py <真人稿.jsonl> <输出目录> <美元上限> [最多几篇]"""
import json, os, re, sys, threading, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
src, out, cap = Path(sys.argv[1]), Path(sys.argv[2]), float(sys.argv[3]); lim = int(sys.argv[4]) if len(sys.argv) > 4 else 10**9
out.mkdir(parents=True, exist_ok=True); KEY = os.environ['OPENROUTER_API_KEY']; lock = threading.Lock()
DS = 'deepseek/deepseek-v4.1-flash-1214'
# 模型 → (每隔几篇写一篇, 附加参数)
WHO = {DS: (1, {'reasoning': {'enabled': False}}), 'moonshotai/kimi-k3.2-flash': (2, {}), 'google/gemini-3.8-flash': (3, {'reasoning': {'effort': 'low'}}),
       'openai/gpt-6.2-sol': (4, {'reasoning': {'effort': 'low'}}), 'anthropic/claude-opus-5.6': (6, {})}
ASK = {'媒体稿': '你是科技媒体的作者。根据下面的资料写一篇中文稿件，约 {n} 字。直接输出标题和正文。', '公众号': '根据下面的资料写一篇微信公众号文章，约 {n} 字。直接输出标题和正文。',
       '要自然': '根据下面的资料写一篇科技文章，约 {n} 字。写得自然，像真人作者写的，不要有 AI 味。直接输出标题和正文。'}
log = out / '花费.jsonl'; spent = sum(json.loads(l)['usd'] for l in log.open()) if log.exists() else 0.0
def call(model, prompt, extra, js=False):
    global spent
    if spent >= cap: raise RuntimeError('到花费上限')
    b = {'model': model, 'messages': [{'role': 'user', 'content': prompt}], 'max_tokens': 12000, 'usage': {'include': True}, **extra}
    if js: b['response_format'] = {'type': 'json_object'}
    for k in range(3):
        try:
            r = json.load(urllib.request.urlopen(urllib.request.Request('https://openrouter.ai/api/v1/chat/completions', json.dumps(b).encode(), {'Authorization': 'Bearer ' + KEY, 'Content-Type': 'application/json'}), timeout=240))
            c = r['choices'][0]; u = (r.get('usage') or {}).get('cost') or 0
            with lock: spent += u; log.open('a').write(json.dumps({'model': model, 'usd': u}) + '\n')
            if c.get('finish_reason') == 'length' or not (c['message'].get('content') or '').strip(): raise RuntimeError('回答不完整')
            return c['message']['content']
        except Exception as e:
            err = e; body = e.read()[:200] if hasattr(e, 'read') else ''
            if getattr(e, 'code', 0) in (400, 401, 402, 403, 404): raise RuntimeError(f'{model} {e.code} {body}')
            time.sleep(4 * (k + 1))
    raise RuntimeError(f'{model} {err}')
CARD = '''把下面这篇文章拆成写稿资料，输出 JSON：{{"题目方向": "一句话，不照抄原标题", "事实": ["……"], "引语": ["谁说了什么"], "作者观点": ["……"]}}
事实 10～20 条，每条用电报体短句，保留人名、数字、时间，不保留原文的句式和修辞。作者观点最多 4 条。

文章标题：{t}
{c}'''
def one(i, x):
    p = out / (re.sub(r'\W+', '_', x['id'])[-60:] + '.json'); d = json.loads(p.read_text()) if p.exists() else {'人': x, 'AI': {}}
    n = len(re.findall(r'[\u4e00-\u9fff]', x['text']))
    if '卡' not in d: d['卡'] = json.loads(call(DS, CARD.format(t=x['title'], c=x['text']), WHO[DS][1], True)); p.write_text(json.dumps(d, ensure_ascii=False))
    for m, (k, ex) in WHO.items():
        if i % k or m in d['AI']: continue
        a = list(ASK)[(i // k) % 3]
        try: t = call(m, ASK[a].format(n=round(n, -2)) + '\n\n资料：\n' + json.dumps(d['卡'], ensure_ascii=False, indent=1), ex)
        except RuntimeError as e: print(i, e, flush=True); continue
        d['AI'][m] = {'问法': a, 'text': t}; p.write_text(json.dumps(d, ensure_ascii=False))
    return len(d['AI'])
L = [json.loads(l) for l in src.open()][:lim]
def safe(a):
    try: return one(*a)
    except Exception as e: print(a[0], repr(e)[:200], flush=True); return 0
with ThreadPoolExecutor(24) as ex: r = list(ex.map(safe, enumerate(L)))
print('真人稿', len(L), 'AI 稿', sum(r), f'累计 ${spent:.3f}')
