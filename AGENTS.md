# aiwei-lint

量中文稿子 AI 味的命令行工具，用法和口径见 `README.md`。

- `aiwei.py` 和 `feats.py` 只用标准库，不调模型。
- 语料、抓来的文章、生成的 AI 稿都在 `_local/`，不进仓库；仓库里不写被检测账号的名字。
- 改特征或词表后重跑 `build/train.py` 和 `build/bench.py`，成绩写回 README。比较只在同一年内做。
- 评测集在 `_local/eval/`，里面的真人稿不许进训练（`不进训练.txt`，`mine.load` 会自动避开）。
- 评测和训练用的 AI 稿一律走 API，不用 `claude -p` 或 `codex exec` 写，命令行自带的系统提示会压低 AI 味。
- 测试：`python3 -m unittest -q`
- 设置由 `build/tune.py` 只看训练数据选（整家模型加题目一起留出）。`build/lock_exam.py` 是锁定考卷，定稿后才考；2026-12-27 已经看过一次成绩，再调参数要换一份新的。
- 官媒稿进训练必须真假成对，只加真人那一侧会把工具带偏。没进训练的那一半用 `build/official.py --半` 检验误伤。记者会问答和讲话不进训练，新旧两期的分数应当接近。
- 真人稿和 AI 稿比较之前都要过 `build/hf/rebuild.py` 的 `norm` 统一排版。没统一时数空行就能全对，旧成绩因此偏高。加新特征先看它是不是在认排版。
