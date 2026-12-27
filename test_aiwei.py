import json, subprocess, sys, unittest
from pathlib import Path
from aiwei import D, scan
from feats import PAT, clean, feats
AI = """真正的关键，从来不是模型有多大，而是它能不能把话说清楚。这意味着，恰恰是那些看似朴素的问题，更值得被放在一起看。\n""" * 12
MAN = """我昨天试了一下新版本，其实比较慢，但是因为网速不太好，所以也说不准是谁的问题。后来换了个地方就好了，速度快了很多，不过电池掉得也快，一下午就没了。朋友说他那台也这样。\n""" * 12
class T(unittest.TestCase):
    def test_order(s): s.assertGreater(scan(AI)['原始分'], scan(MAN)['原始分'])
    def test_hits(s):
        s.assertTrue(PAT['不是A而是B'].search('这不是模型的问题，而是数据的问题')); s.assertFalse(PAT['不是A而是B'].search('他不是我同事')); s.assertEqual(len(PAT['破折号'].findall('一——二')), 1)
    def test_line(s): x = scan('# 标题\n\n' + AI)['句子'][0]; s.assertEqual(x['行'], 3)
    def test_markdown(s): s.assertNotIn('http', clean('[字](https://a.com)和```x\nhttp\n```'))
    def test_layout(s): s.assertAlmostEqual(scan(MAN)['原始分'], scan('# 总标题\n\n' + MAN.replace('\n', '\n\n**一、小标题**\n\n'))['原始分'], places=2)      # 标题、空行、加粗不该影响分数
    def test_empty(s): s.assertEqual(scan('')['字数'], 0); feats('没有句号')
    def test_params(s): s.assertEqual(len(D['模型']['特征']), len(D['模型']['权重'])); s.assertEqual(len(D['真人分数']), 101)
    def test_cli(s):
        p = Path(__file__).parent / 'README.md'; r = subprocess.run([sys.executable, 'aiwei.py', str(p), '--json'], capture_output=True, text=True, cwd=p.parent); s.assertEqual(r.returncode, 0, r.stderr); json.loads(r.stdout)
if __name__ == '__main__': unittest.main()
