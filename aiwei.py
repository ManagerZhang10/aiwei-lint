#!/usr/bin/env python3
"""aiwei：量一篇中文稿子的 AI 味，指出是哪几处。不调模型，不联网，只用标准库。

  python3 aiwei.py 稿.md              总分、偏离真人的指标、该看的句子
  python3 aiwei.py 新稿.md --比 旧稿.md   改完有没有变好
  python3 aiwei.py *.md --简           每篇一行
  python3 aiwei.py 稿.md --json        给程序用
"""
import argparse, json, math, re, sys
from bisect import bisect_right
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from feats import PAT, body, clean, feats, han
D = json.loads((Path(__file__).resolve().parent / 'data/参数.json').read_text())
W = [(x['词'], x['分']) for x in D['词表']]
TIP = {'背后': '「背后的逻辑」这类话换成具体原因', '用词不重复': '同一个东西别换着叫，该重复就重复', '句长': '句子切得太碎，能连的连起来', '小句长': '逗号之间切得太碎', '小句长起伏': '每个小句差不多长，读着像节拍器', '句长起伏': '句子长短太整齐',
       '短句占比': '短句太多，像在喊口号', '不是A而是B': '直接说是什么，别先立个靶子', '宣告式冒号': '把冒号前那句帽子去掉，直接说', '分号': '分号改成句号或逗号', '破折号': '破折号改成逗号或句号',
       '三连并列': '三个并排的，留最要紧的一个', '不仅还更': '拆开说，或只留后半句', '这意味着': '删掉这句帽子，直接说结果', '真正的关键': '别宣布这是关键，把它讲清楚', '引号强调': '去掉引号，换成平常的词',
       '从A到B': '看是不是凑出来的气势', '词_我我们': '该说「我」的地方说我', '词_其实': '口语连接词偏少', '词_但是不过': '转折偏少，句子之间缺推着走的词', '词_因为所以': '因果没说出来', '词_目前': '缺时间词', '词_比较': '程度词偏少', 'AI高频词': '看下面列出的句子'}

def lex(s):
    n = max(1, han(s)) / 1000; return math.sqrt(sum(v * min(3, s.count(w)) for w, v in W if w in s) / n)
def pct(v, q): return round(100 * bisect_right(q, v) / len(q))
def score(raw):
    s = '\n'.join(body(clean(raw))); f = feats(raw); f['AI高频词'] = lex(s); m = D['模型']
    return m['截距'] + sum(w * max(lo, min(4, (min(f[k], 60) - a) / d)) for k, w, a, d, lo in zip(m['特征'], m['权重'], m['均值'], m['标准差'], m.get('下限', [-4] * 99))), f, s
def scan(raw):
    z, f, s = score(raw); m = D['模型']
    out = {'字数': han(s), 'AI味': pct(z, D['真人分数']), '像AI稿': pct(z, D['AI分数']), '原始分': round(z, 2), '指标': [], '句子': []}
    for k, w in zip(m['特征'], m['权重']):
        q = D['真人分布'].get(k)
        if not q or abs(w) < .05 or k not in TIP or k.startswith('词_'): continue
        p = pct(f[k], q); p = p if w > 0 else 100 - p
        if p >= 90 and (w < 0 or f[k] > 0): out['指标'].append({'项': k, '你': round(f[k], 2), '真人中位': round(q[len(q) // 2], 2), 'AI中位': D['AI中位'][k], '比真人偏': p, '改法': TIP.get(k, '')})
    out['指标'].sort(key=lambda x: -x['比真人偏'])
    for i, line in enumerate(raw.splitlines(), 1):
        if re.match(r'\s*(#|\||>|```|!\[)', line): continue
        for x in re.split(r'(?<=[。！？!?])', clean(line)):
            if han(x) < 4: continue
            hit = [(k, 1.2) for k in D['句式'] if PAT[k].search(x)]; seen = ''
            for w, v in sorted(W, key=lambda a: -len(a[0])):
                if w in x and w not in seen and v >= .8: hit.append((w, v)); seen += '|' + w
            v = sum(b for _, b in hit)
            if v >= 2.5: out['句子'].append({'行': i, '分': round(v, 1), '命中': [a for a, _ in hit], '句': x.strip()})
    out['句子'].sort(key=lambda x: -x['分']); return out
def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('稿', nargs='+'); a.add_argument('--比', metavar='旧稿'); a.add_argument('--简', action='store_true'); a.add_argument('--json', action='store_true'); a.add_argument('--句', type=int, default=12, help='最多列几句'); o = a.parse_args()
    R = [(p, scan(Path(p).read_text(encoding='utf-8'))) for p in o.稿]
    if o.json: return print(json.dumps({p: r for p, r in R}, ensure_ascii=False, indent=1))
    if o.简:
        for p, r in sorted(R, key=lambda x: -x[1]['原始分']): print(f"{r['AI味']:>3}  {r['字数']:>6}字  {Path(p).name}")
        return
    for p, r in R:
        print(f"{Path(p).name}  {r['字数']} 字\nAI 味比 {r['AI味']}% 的真人稿重（真人稿取自 {D['说明']['真人年份']} 年 {D['说明']['真人篇数']} 篇）" + ('。不到 800 字，只作参考' if r['字数'] < 800 else ''))
        if o.比:
            b = scan(Path(o.比).read_text(encoding='utf-8')); print(f"旧稿 {b['AI味']}% → 这版 {r['AI味']}%，原始分 {b['原始分']} → {r['原始分']}")
        if r['指标']:
            print('\n偏离真人的地方')
            for x in r['指标']: print(f"  {x['项'].replace('词_', '用词·')}：你 {x['你']}，真人一般 {x['真人中位']}，AI 一般 {x['AI中位']}。{x['改法']}")
        if r['句子']:
            print(f"\n先看这几句（共 {len(r['句子'])} 句）")
            for x in r['句子'][:o.句]: print(f"  第 {x['行']} 行 [{'、'.join(x['命中'])}] {x['句'][:90]}")
if __name__ == '__main__': main()
