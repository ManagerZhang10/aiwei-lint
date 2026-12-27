"""合并四站存档，删掉同站反复出现的页脚页眉行。"""
import json, re, random
from collections import Counter
from pathlib import Path
R = Path(__file__).resolve().parent.parent / '_local/raw'; o = []; han = lambda s: len(re.findall(r'[\u4e00-\u9fff]', s))
for s in ('huxiu', 'ifanr', 'geekpark', 'leiphone'):
    L = [json.loads(l) for l in (R / f'wb_{s}.jsonl').open()]; c = Counter(p for x in L for p in set(x['text'].splitlines()))
    for x in L:
        x['text'] = '\n'.join(p for p in x['text'].splitlines() if c[p] == 1 and not re.search(r'赞赏|下载.{0,6}客户端|公司地址|【早报】|关注这个号|邮箱', p))
        if 800 <= han(x['text']) <= 6000: o.append(x)
random.seed(4); random.shuffle(o); (R / 'wb.jsonl').write_text(''.join(json.dumps(x, ensure_ascii=False) + '\n' for x in o)); print(len(o), Counter(x['source'] for x in o))
