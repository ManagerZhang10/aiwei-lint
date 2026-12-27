"""2026 年真人侧：文稿库里的公众号长文 + 腾讯上专业媒体的报道和评论。混进少量 AI 辅助稿只会让差别变小，不会凭空造出差别。
用法：python3 pick_2026.py <文稿库> <qq.jsonl> <输出.jsonl>"""
import json, random, re, sys
from collections import Counter
from pathlib import Path
han = lambda s: len(re.findall(r'[\u4e00-\u9fff]', s))
PRO = set('华夏时报 观察者网 凤凰网 财联社 钛媒体APP 中国新闻周刊 每日经济新闻 澎湃新闻 21世纪经济报道 华尔街见闻 红星新闻 第一财经 新京报 爱范儿 经济观察报 九派财经 时代周报 差评XPIN 创业邦 半导体行业观察 字母AI 虎嗅APP 新眸 亿欧网 蓝鲸新闻 财富中文网 智东西 红星资本局 中国企业家 首席商业评论 时代投研 中国青年报 子弹财观 21世纪商业评论 南方都市报 封面新闻 棱镜 镜相工作室 凤凰WEEKLY 腾讯科技 财天COVER 经济日报'.split())
o = []
for p in Path(sys.argv[1]).rglob('*.md'):
    if p.parts[-2].startswith('_') or '_剔除' in str(p): continue
    t = p.read_text(errors='ignore'); m = re.match(r'(?s)---\n(.*?)\n---\n(.*)', t)
    if not m or not re.search(r'(?m)^日期: 2026', m[1]) or not re.search(r'链接: https?://(mp\.weixin|news\.qq|view\.inews|01\.me)', m[1]): continue
    b = '\n'.join(l for l in m[2].splitlines() if not re.search(r'!\[|点赞|在看|扫码|公众号|^#+ *$', l)).strip(); g = lambda k: (re.search(rf'(?m)^{k}: (.*)$', m[1]) or ['', ''])[1]
    if han(b) >= 900 and han(b) / max(1, len(b)) > .55: o.append(dict(id=p.stem, title=g('标题'), date=g('日期'), source='文稿库', outlet=g('作者'), text=b))
q = [json.loads(l) for l in open(sys.argv[2])]
o += [dict(id=x['id'], title=x['title'], date=x['date'], source='腾讯专业媒体', outlet=x['source'], text=x['text']) for x in q if x['source'] in PRO and x.get('体裁') in ('采访报道', '评论分析') and han(x['text']) >= 900]
c = Counter(); random.seed(6); random.shuffle(o); k = []
for x in o:      # 一个作者最多 12 篇，免得学成某个人的口气
    if c[x['outlet']] < 12: c[x['outlet']] += 1; k.append(x)
Path(sys.argv[3]).write_text(''.join(json.dumps(x, ensure_ascii=False) + '\n' for x in k)); print(len(k), Counter(x['source'] for x in k), len(c), c.most_common(30))
