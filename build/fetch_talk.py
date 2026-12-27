"""取公开的讲话、演讲、现场问答。长的按 1800 字切段，一场最多 6 段。用法：python3 -I fetch_talk.py <输出.jsonl>"""
import html, json, re, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urljoin
UA = {'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/143.0 Safari/537.36'}
def get(u):
    for k in range(2):
        try: b = urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=25).read(); time.sleep(.5); return b.decode('utf8', 'ignore')
        except Exception as e: err = e; time.sleep(2)
    print('没取到', u, repr(err)[:80]); return ''
U = [('演讲采访', '2019-2021', '任正非 2019 采访', 'https://www.digitaling.com/articles/157541.html'), ('演讲采访', '2019-2021', '任正非 2019 采访', 'https://thepaper.cn/newsDetail_forward_3498902'), ('演讲采访', '2019-2021', '雷军 2020 演讲', 'https://tech.ifeng.com/c/7yrMJlraCqe'),
     ('演讲采访', '2019-2021', '清华校长 2019', 'https://www.tsinghua.edu.cn/info/1182/50078.htm'), ('演讲采访', '2025-2026', '雷军 2025 演讲', 'https://news.bjd.com.cn/2025/09/25/11323939.shtml'), ('演讲采访', '2025-2026', '马化腾 2026 年会', 'https://hao.cnyes.com/post/232932'),
     ('演讲采访', '2025-2026', '清华校长 2026', 'https://www.tsinghua.edu.cn/info/3289/127053.htm'), ('演讲采访', '2025-2026', '武汉工商学院校长 2026', 'https://new.qq.com/rain/a/20260619A04XFC00'), ('演讲采访', '2025-2026', '武汉学院 2026', 'https://www.whxy.edu.cn/info/1011/22505.htm')]
B = 'https://www.mfa.gov.cn/web/fyrbt_673021/jzhsl_673025/'
def lst(n):
    u = B if n == 0 else f'{B}index_{n}.shtml'; return [(d, urljoin(B, x)) for x, d in re.findall(r'href="(\./20\d{4}/t(\d{8})_\d+\.s?html)"[^>]*>[^<]*记者会', get(u))]
with ThreadPoolExecutor(3) as ex: M = sorted({z for r in ex.map(lst, [0, 1, 30, 34, 36, 38, 40, 42]) for z in r})
new, old = [z for z in M if z[0] >= '2026'], [z for z in M if z[0] < '20221130']; print('记者会 2026', len(new), '2022-11 之前', len(old), old[:1], old[-1:])
U += [('外交部现场问答', '2025-2026', d, u) for d, u in new[::max(1, len(new) // 25)][:25]] + [('外交部现场问答', '2019-2021', d, u) for d, u in old[::max(1, len(old) // 25)][:25]]
def one(a):
    g, t, n, u = a; h = re.sub(r'(?is)<(script|style)\b.*?</\1>', '', get(u)); P = [html.unescape(re.sub(r'<[^>]+>', '', p)).strip() for p in re.split(r'(?i)</p>|<br\s*/?>|</div>', h)]
    P = [p for p in P if len(re.findall(r'[\u4e00-\u9fff]', p)) >= 14 and not re.search(r'版权|备案|客户端|责任编辑|扫码|登录|许可证|未经授权', p) and re.search(r'[。！？”]$', p)]; o, b = [], ''
    for p in P:
        b += p + '\n'
        if len(b) >= 1800: o.append(b); b = ''
    if len(b) >= 900: o.append(b)
    return [dict(id=f'{u}#{i}', title=n, source=n if g == '演讲采访' else '外交部', 类=g, 期=t, text=x) for i, x in enumerate(o[:6 if g == '演讲采访' else 2])]
with ThreadPoolExecutor(4) as ex: X = [x for r in ex.map(one, U) for x in r]
Path(sys.argv[1]).write_text(''.join(json.dumps(x, ensure_ascii=False) + '\n' for x in X))
from collections import Counter; print(len(X), Counter((x['类'], x['期']) for x in X), Counter(x['source'] for x in X))
