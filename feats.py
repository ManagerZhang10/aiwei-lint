"""数一篇中文稿子的写法特征。只用标准库，不调模型。"""
import re, statistics as st
HAN = re.compile(r'[\u4e00-\u9fff]')
han = lambda s: len(HAN.findall(s))
Q = r'[^。！？!?\n]'
# 句式：每千字几处，能定位到原文
PAT = {
    '不是A而是B': rf'(?:并不是|不是|并非|不再是|不只是|不仅是|不仅仅是|不在于){Q}{{1,60}}?(?:而是|而在于|更是)|不是{Q}{{1,30}}，(?:是|更是){Q}',
    '不仅还更': rf'(?:不仅|不只|不单){Q}{{1,50}}?(?:还|更|也)',
    '这意味着': r'(?:这|也|就|这也|这就)意味着|这(?:也)?(?:说明|表明)',
    '真正的关键': r'真正(?:的|让|需要|重要|值得|决定|改变|考验)|(?:关键|核心|本质|重点|难点|答案|问题)(?:就)?(?:在于|是)',
    '宣告式冒号': rf'(?:^|(?<=[。！？\n])){Q}{{2,16}}：(?![“"「])(?={Q}{{6,}})',
    '破折号': r'——|—(?!—)',
    '分号': r'；',
    '引号强调': r'[“"「][\u4e00-\u9fffA-Za-z]{2,8}[”"」](?![，。]?(?:他|她|[\u4e00-\u9fff]{1,6}(?:说|表示|称)))',
    '三连并列': r'[\u4e00-\u9fffA-Za-z0-9]{2,12}、[\u4e00-\u9fffA-Za-z0-9]{2,12}、[\u4e00-\u9fffA-Za-z0-9]{2,12}|(?:从[^，。\n]{1,14}到[^，。\n]{1,14}，?再?到)',
    '从A到B': rf'从{Q}{{1,16}}(?:到|走向|转向|变成){Q}{{1,16}}[，。]',
    '当字开头': rf'(?:^|(?<=[。！？\n]))当{Q}{{4,40}}[，时]',
    '对冲词': r'或许|也许|某种程度上|一定程度上|未必|并不意味着|尚待|仍需|仍然',
    '设问': r'？',
    '在背景下': rf'(?:随着|在){Q}{{2,30}}(?:的背景下|的今天|的时代|的浪潮|的热潮|的推动下|之下，|之后，)',
    '背后': r'的背后|背后的|背后，',
    '正在': r'正在|正成为|正变得|正从|正以',
}
PAT = {k: re.compile(v, re.M) for k, v in PAT.items()}
# 虚词口语词：真人常用
WORD = {'了': '了', '就': '就', '很': '很', '也': '也', '都': '都', '的': '的', '而': '而', '一个': '一个', '我我们': '我', '但是不过': '但是|不过|可是', '因为所以': '因为|所以|因此', '其实': '其实', '目前': '目前|现在|如今', '表示说': '表示|说|称|认为', '进行': '进行|实现|提供|通过', '被': '被', '比较': '比较|非常|特别|十分|相当'}
WORD = {k: re.compile(v) for k, v in WORD.items()}

FULL = {',': '，', ':': '：', ';': '；', '?': '？', '!': '！'}
def clean(t):
    t = re.sub(r'(?<=[\u4e00-\u9fff”"」）)])[,:;?!](?!\d|//)', lambda m: FULL[m[0]], t)      # 半角标点当全角数
    t = re.sub(r'(?s)\A---\n.*?\n---\n', '', t); t = re.sub(r'(?s)```.*?```|<!--.*?-->', '', t); t = re.sub(r'(?m)^\|.*$|!\[[^\]]*\]\([^)]*\)', '', t)
    t = re.sub(r'\[([^\]]*)\]\([^)]*\)', r'\1', t); return re.sub(r'(?<![\w/])[*_]{1,3}|[*_]{1,3}(?![\w/])|`', '', t).strip()
def body(t):
    """去掉标题、图注这类没有句末标点的短行，剩正文段落。真人稿和 AI 稿的标题写法不一样，留着会变成认排版。"""
    L = [p.strip() for p in t.splitlines() if han(p) >= 1 and not re.match(r'\s*#{1,6}\s', p)]; K = [p for p in L if len(p) > 30 or re.search(r'[。！？；：…”」），、,.!?;:]$', p)]
    return K if sum(map(han, K)) >= .7 * sum(map(han, L)) else L      # 整篇都不打句号的，照原样留着
def heads(t):
    return [p for p in t.splitlines() if re.match(r'\s*#{2,6}\s', p) or (4 <= han(p) <= 26 and not re.search(r'[。！？；，]\s*$', p) and re.match(r'\s*(?:[一二三四五六七八九十]+、|0?\d{1,2}[.、 ])', p))]
def sents(P): return [s for p in P for s in re.split(r'(?<=[。！？!?])[”"」]?', p) if han(s) >= 2]
def cv(x): return st.pstdev(x) / st.mean(x) if len(x) > 2 and st.mean(x) else 0.0
def ttr(c, w=400):
    """每 400 字里不同二字组的占比，越高越不肯重复用词。"""
    b = [c[i:i + 2] for i in range(len(c) - 1)]; k = [len(set(b[i:i + w])) / w for i in range(0, len(b) - w + 1, w // 2)]
    return st.mean(k) if k else len(set(b)) / max(1, len(b))
def feats(raw):
    t = clean(raw); P = body(t); s = '\n'.join(P); n = max(1, han(s)) / 1000; S = sents(P); L = [han(x) for x in S]
    C = [han(c) for x in S for c in re.split(r'[，,；;：:]', x) if han(c)]; pl = [han(p) for p in P]
    f = {k: len(r.findall(s)) / n for k, r in PAT.items()}
    f.update({'词_' + k: len(r.findall(s)) / n for k, r in WORD.items()})
    f.update({'句长': st.mean(L) if L else 0, '句长起伏': cv(L), '小句长': st.mean(C) if C else 0, '小句长起伏': cv(C), '段长': st.mean(pl) if pl else 0, '段长起伏': cv(pl),
              '短句占比': sum(x <= 10 for x in L) / max(1, len(L)), '长句占比': sum(x >= 50 for x in L) / max(1, len(L)), '小标题': len(heads(t)) / n, '用词不重复': ttr(''.join(HAN.findall(s))),
              '逗号': (s.count('，') + s.count(',')) / n, '数字': len(re.findall(r'\d+(?:\.\d+)?', s)) / n, '英文词': len(re.findall(r'[A-Za-z]{2,}', s)) / n})
    return f
