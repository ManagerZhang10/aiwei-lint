"""给公开检测器打分当对照，结果存 _local/hf/分数_<名字>.json（篇目编号 → 分数，越高越像 AI）。只算还没有分数的篇目，真人稿和 AI 稿先统一排版。
用法：uv run --with torch --with transformers python build/baselines.py <hc3|mpu2|mpu3|fdgpt>... [--试]"""
import json, sys, time
from pathlib import Path
import torch
from transformers import AutoModelForCausalLM, AutoModelForSequenceClassification, AutoTokenizer, BertTokenizer
R = Path(__file__).resolve().parent.parent; sys.path[:0] = [str(R), str(R / 'build'), str(R / 'build/hf')]
from hf_items import items, why; from rebuild import norm
CLS = {'hc3': 'Hello-SimpleAI/chatgpt-detector-roberta-chinese', 'mpu2': 'yuchuantian/AIGC_detector_zhv2', 'mpu3': 'yuchuantian/AIGC_detector_zhv3'}      # 三个都是 1 = AI
loc = lambda w, n: str(d) if (d := R / f'_local/hf/models/{w}').exists() else n      # 先用下载好的
dev = 'mps' if torch.backends.mps.is_available() else 'cpu'
def run(who, L, save):
    out = {}; t0 = time.time()
    if who in CLS:
        tok = BertTokenizer.from_pretrained(loc(who, CLS[who]))
        m = AutoModelForSequenceClassification.from_pretrained(loc(who, CLS[who])).to(dev).eval()
        B = [(x['id'], c) for x in L for c in [x['text'][j:j + 500] for j in range(0, min(len(x['text']), 4000), 500)] if len(c) > 150 or len(x['text']) <= 150]      # 长文每 500 字一段，各段平均
        for j in range(0, len(B), 16):
            e = tok([c for _, c in B[j:j + 16]], truncation=True, max_length=512, padding='max_length', return_tensors='pt').to(dev); g = m(**e).logits; d = (g[:, 1] - g[:, 0]).float().cpu().tolist()
            for (k, _), v in zip(B[j:j + 16], d): out.setdefault(k, []).append(v)
        out = {k: sum(v) / len(v) for k, v in out.items()}
    else:      # Fast-DetectGPT 的解析式，采样和打分用同一个小模型；词表很大，分块算省内存
        n = loc('fdgpt', 'Qwen/Qwen3-0.6B'); tok = AutoTokenizer.from_pretrained(n); m = AutoModelForCausalLM.from_pretrained(n, dtype=torch.float16).to(dev).eval()
        for x in L:
            t = tok(x['text'], truncation=True, max_length=1024, return_tensors='pt').input_ids.to(dev); h = m.model(t).last_hidden_state[0, :-1]; a = [0.] * 2
            for i in range(0, len(h), 128):
                lp = torch.log_softmax(m.lm_head(h[i:i + 128]).float(), -1); p = lp.exp(); mu = (p * lp).sum(-1); a[0] += (lp.gather(1, t[0, 1 + i:1 + i + len(lp), None])[:, 0] - mu).sum(); a[1] += ((p * lp.square()).sum(-1) - mu.square()).sum()
            out[x['id']] = float(a[0] / a[1].sqrt())
    save(out); print(who, len(out), dev, f'{time.time() - t0:.0f} 秒', flush=True)
if __name__ == '__main__':
    A = [{**x, 'text': norm(x['text'])} for x in items() if not x['label'] or not why(x)]
    with torch.no_grad():
        for w in [a for a in sys.argv[1:] if a != '--试']:
            f = R / f'_local/hf/分数_{w}.json'; S = json.loads(f.read_text()) if f.exists() else {}; L = [x for x in A if x['id'] not in S]
            if '--试' in sys.argv: run(w, L[:24], lambda o: None); continue
            if L: run(w, L, lambda o: f.write_text(json.dumps({**S, **o})))
