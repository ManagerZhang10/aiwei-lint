"""按成绩表生成评测集的说明页 _local/hf/repo/README.md。用法：python3 build/hf_card.py"""
import json
from collections import Counter
from pathlib import Path
D = Path(__file__).resolve().parent.parent / '_local/hf/repo'; rd = lambda f: [json.loads(l) for l in (D / f).open()]
S = json.loads((D / 'leaderboard.json').read_text()); H, A, W = rd('human.jsonl'), rd('ai.jsonl'), rd('withheld.jsonl')
NAME = {'aiwei': '[aiwei](https://github.com/ManagerZhang10/aiwei-lint)（本评测集作者的工具 / by the authors of this benchmark）', 'mpu3': '[AIGC_detector_zhv3](https://huggingface.co/yuchuantian/AIGC_detector_zhv3)', 'mpu2': '[AIGC_detector_zhv2](https://huggingface.co/yuchuantian/AIGC_detector_zhv2)',
        'hc3': '[chatgpt-detector-roberta-chinese](https://huggingface.co/Hello-SimpleAI/chatgpt-detector-roberta-chinese)', 'fdgpt': 'Fast-DetectGPT（解析式 / analytic，Qwen3-0.6B）', 'rule': '只数「不是 A 而是 B」 / counting one phrase pattern'}
T = ('unseen_2026', 'test_2026', 'test_old'); cell = lambda v: f"{v['auc']:.2f} / {v['tpr5']:.0%}"
board = '\n'.join(f"| {NAME[n]} | " + ' | '.join(cell(v[t + '/all']) for t in T) + f" | {cell(v['unseen_2026/natural'])} |" for n, v in sorted(S.items(), key=lambda z: -z[1]['unseen_2026/all']['auc']))
n = lambda L, s: sum(x['split'] == s for x in L); mods = lambda s: '、'.join(sorted({x['model'].split('/')[-1] for x in A if x['split'] == s})); why = Counter(x['reason'] for x in W); org = Counter(x['origin'] for x in H)
(D / 'README.md').write_text(f'''---
language: [zh]
license: cc-by-nc-4.0
task_categories: [text-classification]
tags: [ai-generated-text-detection, machine-generated-text, chinese, news, benchmark]
pretty_name: aiwei-bench 中文 AI 稿识别评测集
size_categories: [1K<n<10K]
configs:
- config_name: ai
  data_files: ai.jsonl
  default: true
- config_name: human
  data_files: human.jsonl
- config_name: withheld
  data_files: withheld.jsonl
---

# aiwei-bench：中文 AI 稿识别评测集

真人写的中文媒体稿，和 {len({x['model'] for x in A})} 个大模型就同一批题写的稿，比谁能分清。

*A benchmark for telling Chinese news and blog articles written by people from articles that {len({x['model'] for x in A})} large language models wrote on the same topics, in the same year. English summary at the end.*

> **`ai.jsonl` 里的文章全部由 AI 合成，会有编造和错误，不是新闻，请勿引用或转载。** 文中的公司和人物是真实的，说法不一定是。

## 特点

- **同一年、同一题。** 每篇 AI 稿都对着一篇真人稿的题写，年份一致，检测器没法靠新词旧词猜。
- **同一种排版。** 空行、markdown 符号、网址、署名都统一处理过（`rebuild.py` 里的 `norm`），只能靠写法分，不能靠格式分。
- **2026 年的模型。** 另有一组六家模型和一批媒体，用来考没见过的情况。
- **有难题。** 三种写法：媒体稿、自媒体文章，和明确要求「像真人写的，不要有 AI 味」。

## 组成

| 分组 | 真人稿 | AI 稿 | 模型 |
| --- | --- | --- | --- |
''' + '\n'.join(f"| `{t}` | {n(H, t)} | {n(A, t)} | {mods(t)} |" for t in T) + f'''

- `unseen_2026` 是主榜，`test_2026` 是同年的第二组。`test_old` 的真人稿写于 2014～2021 年，AI 稿是今天补写的，混有年代差，只作参考。
- `ai.jsonl` 有全文。`style`：`news` 媒体稿，`blog` 自媒体，`natural` 要求去 AI 味。`human_id` 指向同题的真人稿，`copied` 是连续 20 字以上和原文相同的比例。正文已统一排版，并成一段。
- `human.jsonl` 只有出处链接、字数和正文指纹，**没有原文**，版权归各媒体。用 `rebuild.py` 取回，{org['news2016zh']} 篇来自公开语料 news2016zh，其余来自原网页。
- `withheld.jsonl` 列出没有公开正文的 {len(W)} 篇 AI 稿：洗稿 {why['rewrite']} 篇，照抄原文偏多 {why['copied']} 篇，写到领导人、对真实个人或公司的指控、带网址的 {why['sensitive']} 篇。它们不计入成绩。

## 怎么用

```
python3 rebuild.py --news2016zh news2016zh_valid.json   # 取回真人稿，写到 human_text.jsonl
python3 evaluate.py scores.json                         # scores.json：{{"编号": 分数}}，越高越像 AI
```

## 成绩

每格是 AUC / 误判 5% 真人稿时抓出的 AI 稿比例。

| 检测器 | unseen_2026 | test_2026 | test_old | unseen_2026 里要求去 AI 味的 |
| --- | --- | --- | --- | --- |
{board}

aiwei 占主场便宜：它的训练稿和这里的题来自相近的媒体，`test_2026` 里的模型它训练时也见过；`unseen_2026` 的文章和模型都没见过。其他检测器直接用公开权重，没有调过。长文按 500 字切段取平均，Fast-DetectGPT 只看前 1024 个 token。

完整数字在 `leaderboard.json`。

## 局限

- 真人稿按媒体和年份挑选。2026 年的媒体稿无法逐篇证明没有用过 AI。
- 每组 AI 稿只有 {min(n(A, t) for t in T)} 到 {max(n(A, t) for t in T)} 篇，AUC 相差 0.04 以内不要当真。
- 分数不能用来认定某一篇文章是谁写的。

## 许可

AI 稿、编号和脚本按 CC BY-NC 4.0 提供，仅供研究。真人稿不在许可范围内。有内容需要撤下，请在 Community 里留言。

## English

aiwei-bench pairs human-written Chinese articles with articles that LLMs wrote on the same topic for the same year, so detectors cannot rely on vocabulary drift. Both sides go through the same plain-text normalisation (`norm` in `rebuild.py`), so layout gives nothing away. `ai.jsonl` holds {len(A)} synthetic articles in full. They contain fabricated statements about real companies and people: do not quote them as news. `human.jsonl` holds links and fingerprints for {len(H)} human articles but no text, because the copyright belongs to the publishers; `rebuild.py` fetches them. `withheld.jsonl` lists {len(W)} AI articles whose text is not released (rewrites of the originals, heavy copying, or claims about public figures). `unseen_2026` is the main split. Table cells show AUC and the share of AI articles caught at a 5% false-positive rate. aiwei is made by the authors of this benchmark and was trained on articles from similar outlets.
''')
print((D / 'README.md').read_text()[900:])
