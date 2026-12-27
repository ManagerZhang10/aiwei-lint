"""给近期文章标体裁：推广软文 / 通稿快讯 / 采访报道 / 评论分析 / 其他。只看内容在推销什么，不判断像不像 AI。走 OpenRouter（环境变量 OPENROUTER_API_KEY）。用法：python3 label_type.py <文章.jsonl>"""
import json, os, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
def ask(q):
    b = {'model': 'deepseek/deepseek-v4.1-flash-1214', 'messages': [{'role': 'system', 'content': P}, {'role': 'user', 'content': q}], 'response_format': {'type': 'json_object'}, 'reasoning': {'enabled': False}}
    r = urllib.request.Request('https://openrouter.ai/api/v1/chat/completions', json.dumps(b).encode(), {'Authorization': 'Bearer ' + os.environ['OPENROUTER_API_KEY'], 'Content-Type': 'application/json'})
    return json.loads(json.load(urllib.request.urlopen(r, timeout=120))['choices'][0]['message']['content'])
P = '''判断这篇文章的体裁，只看内容和目的，不评价文笔，也不要猜是谁或什么工具写的。输出 JSON：{"体裁": "推广软文|通稿快讯|采访报道|评论分析|其他", "依据": "一句话"}
推广软文：主要目的是夸某个产品、公司或车型，几乎没有负面信息，也没有独立信源。
通稿快讯：转述官方发布、公告或数据的短消息。
采访报道：有记者自己采访到的人或现场。
评论分析：作者就某件事给出自己的分析。
'''
f = Path(sys.argv[1]); L = [json.loads(l) for l in f.open()]
def one(x):
    if x.get('体裁'): return x
    try: r = ask(f"标题：{x['title']}\n\n{x['text'][:3500]}"); x['体裁'] = r['体裁']; x['依据'] = r['依据']
    except Exception as e: print(x['id'], repr(e)[:100])
    return x
with ThreadPoolExecutor(16) as ex: L = list(ex.map(one, L))
f.write_text(''.join(json.dumps(x, ensure_ascii=False) + '\n' for x in L))
from collections import Counter; print(Counter(x.get('体裁') for x in L))
