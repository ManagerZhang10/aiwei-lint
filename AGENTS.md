# aiwei-lint

量中文稿子 AI 味的命令行工具，用法和口径见 `README.md`。

- `aiwei.py` 和 `feats.py` 只用标准库，不调模型。
- 语料、抓来的文章、生成的 AI 稿都在 `_local/`，不进仓库；仓库里不写被检测账号的名字。
- 改特征或词表后重跑 `build/train.py` 和 `build/bench.py`，成绩写回 README。比较只在同一年内做。
- 评测集在 `_local/eval/`，里面的真人稿不许进训练（`不进训练.txt`，`mine.load` 会自动避开）。
- 评测和训练用的 AI 稿一律走 API，不用 `claude -p` 或 `codex exec` 写，命令行自带的系统提示会压低 AI 味。
- 测试：`python3 -m unittest -q`
