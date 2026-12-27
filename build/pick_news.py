"""从 news2016zh 验证集里筛 2014～2016 年的科技商业稿。用法：python3 -I pick_news.py <valid.json> <输出.jsonl>"""
import json, random, re, sys
han = lambda s: len(re.findall(r'[\u4e00-\u9fff]', s))
T = re.compile('互联网|手机|智能|创业|机器人|人工智能|芯片|软件|电商|App|APP|苹果|谷歌|华为|小米|腾讯|阿里|百度|京东|云计算|大数据|虚拟现实|VR|融资|无人机|自动驾驶|特斯拉|操作系统|算法|程序员|科技')
BAD = re.compile('股吧|涨停|板块|K线|中奖|彩票|招聘|考试|减肥|养生|星座|小说|菜谱|党委|书记')
o, seen = [], set()
for l in open(sys.argv[1], encoding='utf8'):
    d = json.loads(l); t, c = d['title'], d['content']
    if not 900 <= han(c) <= 5000 or len(T.findall(c)) < 12 or not T.search(t) or BAD.search(t): continue
    if c.count('。') < 12 or t[:12] in seen: continue
    seen.add(t[:12]); o.append(dict(id=d['news_id'], title=t, date='2014-2016', source='news2016zh', outlet=d['source'], text=re.sub(r'\s*\n\s*', '\n', c)))
random.seed(1); random.shuffle(o)
open(sys.argv[2], 'w').write(''.join(json.dumps(x, ensure_ascii=False) + '\n' for x in o)); print(len(o), '篇，来源', len({x['outlet'] for x in o}))
