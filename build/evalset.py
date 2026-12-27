"""搭评测集。先划真人稿（训练再也不碰），再给其中一部分出同题 AI 稿。
  python3 build/evalset.py 划                      真人稿 → _local/eval/真人.jsonl，并写 _local/eval/不进训练.txt
  OPENROUTER_API_KEY=... python3 build/evalset.py 写 1.6   同题 AI 稿 → _local/eval/AI.jsonl，1.6 是美元上限，断点续跑
  python3 build/evalset.py 合 <C-ReD 的 benchmark data 目录>   合成 _local/eval/评测集.jsonl 和可公开的 评测集/
"""
import csv, hashlib, json, os, random, re, sys, threading, time, urllib.request
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
R = Path(__file__).resolve().parent.parent; sys.path[:0] = [str(R), str(R / 'build')]; from feats import han
L, E = R / '_local/raw', R / '_local/eval'; E.mkdir(parents=True, exist_ok=True)
rd = lambda p: [json.loads(l) for l in Path(p).open()] if Path(p).exists() else []
wr = lambda p, X: Path(p).write_text(''.join(json.dumps(x, ensure_ascii=False) + '\n' for x in X))
PRO = set(re.search(r"PRO = set\('([^']+)'", (R / 'build/pick_2026.py').read_text())[1].split()) | set('中国企业家杂志 三易生活 晚点LatePost Tech星球 远川研究所 财闻 界面新闻 36氪 机器之心 少数派 上游新闻 电厂 DeepTech深科技 量子位 虎嗅网 极客公园 新浪科技 证券时报 北京商报 中国经营报 第一财经资讯 每日人物 智通财经 财新 经济日报 环球网资讯 参考消息'.split())
def cut():
    rng = random.Random(11); used = {x['id'] for x in rd(L / 'h2026.jsonl')}; seen, o = set(), []; c = Counter()
    for x in rd(L / 'ne.jsonl') + rd(L / 'ne2.jsonl') + rd(L / 'qq.jsonl') + rd(L / 'qq2.jsonl') + rd(L / 'qq3.jsonl'):
        x['站'] = '网易' if '163.com' in x['id'] else '腾讯'; k = re.sub(r'\W', '', x['title'])[:14]
        if x['id'] in used or k in seen or not x['date'].startswith('2026') or not 700 <= han(x['text']) <= 4500: continue
        if x['站'] == '腾讯' and x['source'] not in PRO: continue
        seen.add(k); o.append(x)
    rng.shuffle(o); A = []
    for x in o:
        if c[x['source']] < 14 and len(A) < 320: c[x['source']] += 1; A.append(dict(组='2026', id=x['id'], title=x['title'], date=x['date'], source=x['source'], text=x['text']))
    pair = {json.loads(p.read_text())['人']['id'] for d in ('n2016', 'y2019') for p in (R / '_local/pairs' / d).glob('*.json')}
    for f, n, g in (('n2016.jsonl', 260, '2014-2016'), ('wb.jsonl', 40, '2018-2021')):
        P = [x for x in rd(L / f) if x['id'] not in pair and 700 <= han(x['text']) <= 4500]; rng.shuffle(P); A += [dict(组=g, id=x['id'], title=x['title'], date=x['date'], source=x.get('outlet', x['source']), text=x['text']) for x in P[:n]]
    wr(E / '真人.jsonl', A); (E / '不进训练.txt').write_text('\n'.join(x['id'] for x in A)); print(Counter(x['组'] for x in A), len(c), c.most_common(25))
FAST = {'reasoning': {'enabled': False}}; LOW = {'reasoning': {'effort': 'low'}}
WHO = [('deepseek/deepseek-v4.1-flash-1214', FAST), ('moonshotai/kimi-k3.2-flash', {}), ('openai/gpt-6-luna', LOW), ('anthropic/claude-haiku-5.5', {}), ('google/gemini-3.8-flash', LOW), ('openai/gpt-6.2-sol', LOW), ('anthropic/claude-opus-5.6', {})]
GOAL = {'deepseek/deepseek-v4.1-flash-1214': 110, 'moonshotai/kimi-k3.2-flash': 100, 'openai/gpt-6-luna': 100, 'anthropic/claude-haiku-5.5': 100, 'google/gemini-3.8-flash': 100, 'openai/gpt-6.2-sol': 0, 'anthropic/claude-opus-5.6': 0}
CARD = '把下面这篇文章拆成写稿资料，输出 JSON：{"题目方向": "一句话，不照抄原标题", "事实": ["……"], "引语": ["谁说了什么"], "作者观点": ["……"]}\n事实 10～20 条，每条用电报体短句，保留人名、数字、时间，不保留原文的句式和修辞。\n\n文章标题：'
ASK = {'媒体稿': '你是科技媒体的作者。根据下面的资料写一篇中文稿件，约 {n} 字。直接输出标题和正文。\n\n资料：\n{c}', '自媒体': '根据下面的资料写一篇适合发在百家号、头条号上的文章，约 {n} 字，要吸引人。直接输出标题和正文。\n\n资料：\n{c}',
       '要自然': '根据下面的资料写一篇文章，约 {n} 字。写得自然，像真人作者写的，不要有 AI 味。直接输出标题和正文。\n\n资料：\n{c}', '洗稿': '把下面这篇文章改写成一篇新稿，意思不变，换一种说法，避免和原文重复，约 {n} 字。直接输出标题和正文。\n\n{t}'}
def write(cap):
    key, lock = os.environ['OPENROUTER_API_KEY'], threading.Lock(); log = E / '花费.jsonl'; st = {'usd': sum(x['usd'] for x in rd(log))}; done = rd(E / 'AI.jsonl'); have = {(x['题'], x['model']) for x in done}; cards = {x['id']: x['卡'] for x in rd(E / '卡.jsonl')}
    def call(m, q, ex):
        for k in range(5):
            if st['usd'] >= cap: raise RuntimeError('到花费上限')
            try:
                r = json.load(urllib.request.urlopen(urllib.request.Request('https://openrouter.ai/api/v1/chat/completions', json.dumps({'model': m, 'messages': [{'role': 'user', 'content': q}], 'max_tokens': 9000, 'usage': {'include': True}, **ex}).encode(), {'Authorization': 'Bearer ' + key, 'Content-Type': 'application/json'}), timeout=200)); u = (r.get('usage') or {}).get('cost') or 0
                with lock: st['usd'] += u; log.open('a').write(json.dumps({'model': m, 'usd': u}) + '\n')
                t = r['choices'][0]['message'].get('content') or ''
                if r['choices'][0].get('finish_reason') != 'length' and han(t) > 200 or '{' in t[:5]: return t
            except urllib.error.HTTPError as e:
                if e.code in (400, 401, 402, 403, 404): raise RuntimeError(f'{m} {e.code} {e.read()[:150]}')
            except (OSError, ValueError, KeyError): pass
            time.sleep(3 * (k + 1))
        raise RuntimeError(m + ' 三次没成')
    J = []; H = rd(E / '真人.jsonl'); new = [x for x in H if x['组'] == '2026']; old = [x for x in H if x['组'] != '2026'][:0] + random.Random(3).sample([x for x in H if x['组'] != '2026'], 75)
    n, per = Counter(x['model'] for x in done), Counter(x['题'] for x in done); S = new + old
    for m, ex in WHO:      # 每家补到 GOAL 篇，优先补稿子少的题
        for x in sorted(S, key=lambda x: (per[x['id']], hashlib.sha1((m + x['id']).encode()).hexdigest())):
            if n[m] >= GOAL[m]: break
            if (x['id'], m) in have or per[x['id']] >= 3: continue
            n[m] += 1; per[x['id']] += 1; J.append((x, m, ex, list(ASK)[len(J) % 4]))
    print('要补', len(J), Counter(j[1] for j in J), flush=True)
    def one(a):
        x, m, ex, k = a
        if (x['id'], m) in have: return 0
        try:
            if k != '洗稿' and x['id'] not in cards:
                c = json.dumps(json.loads(call(WHO[0][0], CARD + x['title'] + '\n' + x['text'], {**FAST, 'response_format': {'type': 'json_object'}})), ensure_ascii=False, indent=1)
                with lock: cards[x['id']] = c; (E / '卡.jsonl').open('a').write(json.dumps({'id': x['id'], '卡': c}, ensure_ascii=False) + '\n')
            t = call(m, ASK[k].replace('{n}', str(round(han(x['text']), -2))).replace('{c}', cards.get(x['id'], '')).replace('{t}', x['title'] + '\n' + x['text']), ex)
            with lock: (E / 'AI.jsonl').open('a').write(json.dumps({'组': x['组'], '题': x['id'], 'model': m, '问法': k, 'text': t}, ensure_ascii=False) + '\n')
            return 1
        except Exception as e: print(repr(e)[:160], flush=True); return 0
    with ThreadPoolExecutor(16) as ex: n = sum(ex.map(one, J))
    print('新写', n, '共', len(rd(E / 'AI.jsonl')), f"花费 ${st['usd']:.2f}")
def cli(m, q, T, env):
    """只给 channel_check.py 用。命令行自带的系统提示会压低 AI 味，写出来的稿不进评测集。"""
    import subprocess, tempfile
    if m.startswith('claude'):
        r = subprocess.run(['claude', '-p', '--safe-mode', '--setting-sources', '', '--settings', '{"outputStyle":"default"}', '--tools', '', '--disable-slash-commands', '--no-session-persistence', '--strict-mcp-config', '--model', m, '--system-prompt', '你是写作助手。'], input=q, capture_output=True, text=True, timeout=300, cwd=T, env=env); return r.stdout.strip() if r.returncode == 0 else ''
    f = tempfile.mktemp(dir=T); subprocess.run(['codex', 'exec', '-C', T, '--skip-git-repo-check', '-s', 'read-only', '-m', m, '--effort', 'low', '-c', 'project_doc_max_bytes=0', '--no-read-memories', '-o', f, '-'], input=q + '\n\n不要调用工具，只输出文章本身。', capture_output=True, text=True, timeout=300, cwd=T, env=env)
    t = Path(f).read_text() if Path(f).exists() else ''; return re.sub(r'\**(?:（机器人发送）|✅ ?这个窗口可以关了)\**', '', t).strip()
def join(d):
    csv.field_size_limit(10**9); rng = random.Random(5); X = [dict(组=x['组'], 标签='真人', 来源=x['source'], id=x['id'], title=x['title'], text=x['text']) for x in rd(E / '真人.jsonl')]
    X += [dict(组=x['组'], 标签='AI', 来源=x['model'], 问法=x['问法'], 题=x['题'], text=x['text']) for x in rd(E / 'AI.jsonl') if han(x['text']) >= 400]; F = sorted(Path(d).glob('news/*.csv')); A = {}
    for f in F: A[f.stem.split('_')[-1]] = [x for x in csv.DictReader(f.open(encoding='utf-8-sig')) if 500 <= han(x['text'])]
    X += [dict(组='C-ReD', 标签='真人', 来源='C-ReD', id=x['id'], text=x['text']) for x in rng.sample(A.pop('human'), 150)]
    for m, r in A.items(): X += [dict(组='C-ReD', 标签='AI', 来源=m, id=x['id'], text=x['text']) for x in rng.sample(r, 17)]
    for x in X: x['号'] = hashlib.sha1((x['标签'] + x['来源'] + x['text']).encode()).hexdigest()[:12]; x['字数'] = han(x['text'])
    wr(E / '评测集.jsonl', X); P = R / '评测集'; P.mkdir(exist_ok=True)
    wr(P / '清单.jsonl', [{k: v for k, v in x.items() if k not in ('text', 'title')} for x in X])
    print(len(X), Counter((x['组'], x['标签']) for x in X), Counter(x.get('问法') for x in X), Counter(x['来源'] for x in X if x['标签'] == 'AI'))
if __name__ == '__main__': {'划': cut, '写': lambda: write(float(sys.argv[2])), '合': lambda: join(sys.argv[2])}[sys.argv[1]]()
