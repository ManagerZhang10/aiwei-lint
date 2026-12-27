# aiwei-lint

量中文稿子 AI 味的命令行工具，用法和口径见 `README.md`。

- `aiwei.py` 和 `feats.py` 只用标准库，不调模型。
- 语料、抓来的文章、生成的 AI 稿都在 `_local/`，不进仓库；仓库里不写被检测账号的名字。
- 改特征或词表后重跑 `build/evalu.py`，成绩写回 README。比较只在同一年内做。
- 测试：`python3 -m unittest -q`
