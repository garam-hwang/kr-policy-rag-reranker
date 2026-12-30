# -*- coding: utf-8 -*-
"""Render the V3 results figure (out/results_chart_v3.png) from out/metrics_v3.json.
Panels: A) accuracy on all 90 questions · B) existing 60 vs colloquial 30 · C) latency–accuracy Pareto (fp32/fp16 × Top-K × batch)."""
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.lines import Line2D

HERE = os.path.dirname(os.path.abspath(__file__))
FONT_PATH = "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf"
if os.path.exists(FONT_PATH):
    font_manager.fontManager.addfont(FONT_PATH)
    plt.rcParams["font.family"] = font_manager.FontProperties(fname=FONT_PATH).get_name()
plt.rcParams["axes.unicode_minus"] = False

M = json.load(open(os.path.join(HERE, "out", "metrics_v3.json"), encoding="utf-8"))
S = M["systems"]
DS = M["dataset"]

COLORS = {
    "bm25": "#94a3b8",
    "kure_v1": "#2563eb",
    "bm25_rerank": "#0d9488",
    "kure_v1_rerank": "#ea580c",
    "kure_v1_rerank_filtered": "#7c3aed",
}
SHORT = {
    "bm25": "BM25",
    "kure_v1": "KURE-v1",
    "bm25_rerank": "BM25+RR",
    "kure_v1_rerank": "KURE-v1+RR",
    "kure_v1_rerank_filtered": "KURE-v1+RR+숫자필터",
}
ORDER_A = [s for s in ["bm25", "kure_v1", "bm25_rerank", "kure_v1_rerank", "kure_v1_rerank_filtered"] if s in S]
ORDER_B = ["bm25", "kure_v1", "bm25_rerank", "kure_v1_rerank"]

fig = plt.figure(figsize=(17.4, 10.0), dpi=160)
gs = fig.add_gridspec(2, 2, height_ratios=[1.05, 0.95], width_ratios=[1.12, 1.0],
                      hspace=0.36, wspace=0.20, left=0.055, right=0.985, top=0.915, bottom=0.078)

# ---------------- panel A: accuracy on all 90 questions ----------------
ax = fig.add_subplot(gs[0, 0])
metric_keys = ["recall@1", "mrr@5", "ndcg@5"]
metric_labels = ["Recall@1", "MRR@5", "nDCG@5"]
n = len(ORDER_A)
w = 0.8 / n
x = range(len(metric_keys))
for j, sid in enumerate(ORDER_A):
    vals = [100 * S[sid]["subsets"]["all90"][k] for k in metric_keys]
    xs = [i - 0.4 + w * (j + 0.5) for i in x]
    bars = ax.bar(xs, vals, width=w * 0.9, color=COLORS[sid], label=SHORT[sid],
                  edgecolor="white", linewidth=0.4, zorder=3)
    for b, v in zip(bars, vals):
        ax.text(b.get_x() + b.get_width() / 2, v + 0.9, f"{v:.1f}", ha="center", va="bottom",
                fontsize=6.6, color="#334155", rotation=90)
ax.set_xticks(list(x))
ax.set_xticklabels(metric_labels, fontsize=11)
ax.set_ylim(0, 128)
ax.set_yticks([0, 20, 40, 60, 80, 100])
ax.set_ylabel("정확도 (%) — 전체 90문항 (gold 문서 1건 기준)", fontsize=10)
ax.set_title("A. 검색 정확도 (전체 90문항): 베이스라인 vs 2단계 리랭킹 vs 숫자필터", fontsize=12.5, pad=10)
ax.grid(axis="y", alpha=0.25, zorder=0)
ax.legend(loc="upper center", bbox_to_anchor=(0.5, 1.0), ncol=3, fontsize=8.4,
          frameon=True, facecolor="white", edgecolor="#e2e8f0", framealpha=0.95)
for s in ("top", "right"):
    ax.spines[s].set_visible(False)

# ---------------- panel B: existing 60 vs colloquial 30 (Recall@1) ----------------
ax2 = fig.add_subplot(gs[0, 1])
sub_defs = [("existing60", "기존 60문항 (V2 세트)", "#cbd5e1", "#64748b"),
            ("colloquial30", "구어체·표현변이 30문항", "#fbbf24", "#b45309")]
xs = range(len(ORDER_B))
for k, (sub_key, sub_lab, c1, c2) in enumerate(sub_defs):
    vals = [100 * S[sid]["subsets"][sub_key]["recall@1"] for sid in ORDER_B]
    pos = [i - 0.19 + 0.38 * k for i in xs]
    bars = ax2.bar(pos, vals, width=0.35, color=c1, label=sub_lab, edgecolor="#94a3b8" if k == 0 else "#b45309",
                   linewidth=0.5, zorder=3)
    for b, v in zip(bars, vals):
        ax2.text(b.get_x() + b.get_width() / 2, v + 1.2, f"{v:.1f}", ha="center", va="bottom", fontsize=8.4, color="#334155")
ax2.set_xticks(list(xs))
ax2.set_xticklabels([SHORT[s] for s in ORDER_B], fontsize=9.6)
ax2.set_ylim(0, 122)
ax2.set_yticks([0, 20, 40, 60, 80, 100])
ax2.set_ylabel("Recall@1 (%)", fontsize=10)
ax2.set_title("B. 기존 60문항 vs 구어체·표현변이 30문항 (Recall@1)", fontsize=12.5, pad=10)
ax2.grid(axis="y", alpha=0.25, zorder=0)
ax2.legend(loc="upper center", bbox_to_anchor=(0.5, 1.0), ncol=2, fontsize=8.4,
           frameon=True, facecolor="white", edgecolor="#e2e8f0", framealpha=0.95)
for s in ("top", "right"):
    ax2.spines[s].set_visible(False)

# ---------------- panel C: latency–accuracy Pareto (full-width) ----------------
ax3 = fig.add_subplot(gs[1, :])
grid = M["latency_grid"]
PREC_COLOR = {"fp32": "#1d4ed8", "fp16": "#ea580c"}
PREC_MARK = {"fp32": "o", "fp16": "s"}
rows = sorted(grid, key=lambda r: r["rerank_latency_ms"]["mean_ms"])
# single-batch configs get labels; b8 variants are drawn as small faded points (latency within ~3% of their single-batch twin)
LABEL_OFFSETS = {
    "fp16_top5_b5": (12, 14, "left"),
    "fp16_top10_b10": (0, -20, "center"),
    "fp32_top5_b5": (0, 14, "center"),
    "fp16_top20_b20": (0, -20, "center"),
    "fp32_top10_b10": (0, 14, "center"),
    "fp32_top20_b20": (0, -20, "center"),
}
for r in rows:
    x_ms = r["rerank_latency_ms"]["mean_ms"]
    y_r1 = 100 * r["metrics_all90"]["recall@1"]
    pr = r["precision"]
    is_key = r["config_id"] in LABEL_OFFSETS
    ax3.scatter(x_ms, y_r1, s=120 if is_key else 44, color=PREC_COLOR[pr], marker=PREC_MARK[pr],
                edgecolor="white", linewidth=0.9, zorder=4, alpha=0.95 if is_key else 0.5)
    if is_key:
        star = "★ " if r["config_id"] == "fp16_top5_b5" else ""
        label = f"{star}K{r['top_k']} {pr} · {x_ms:.1f}ms ({r['speedup_rerank_only_vs_fp32_top20_b20']:.1f}×)"
        off_x, off_y, ha = LABEL_OFFSETS[r["config_id"]]
        ax3.annotate(label, (x_ms, y_r1), textcoords="offset points", xytext=(off_x, off_y),
                     ha=ha, fontsize=8.0, color="#9a3412" if star else "#1e293b", zorder=5)
        ax3.plot([x_ms, x_ms], [y_r1, y_r1 + (0.065 if off_y > 0 else -0.065)], color="#94a3b8", linewidth=0.6, zorder=2)
ax3.axhline(100 * grid[0]["metrics_all90"]["recall@1"], color="#94a3b8", linestyle=":", linewidth=1.0, zorder=1)
ax3.text(0.012, 0.95, "모든 10개 설정 정확도 동일: Recall@1 98.9%(전체 90) · 100%(구어체 30) · MRR@5 99.2% · nDCG@5 99.4%\n"
         "→ Pareto 최적 = 최저 지연(fp16 × Top-5) 설정. 변화는 속도뿐.\n"
         "· 작은 반투명 점 4개 = 배치 8개씩 변형(b8), 같은 K의 한 번에 배치와 지연 차이 3% 이내\n"
         "· ★ = 최속: fp16 Top-5 54.8ms (리랭커 13.5×, 전체 10.3×)",
         transform=ax3.transAxes, fontsize=8.0, color="#334155", va="top",
         bbox=dict(boxstyle="round,pad=0.4", facecolor="#f8fafc", edgecolor="#e2e8f0"))
ax3.set_xscale("log")
ax3.set_xlim(32, 1150)
ax3.set_ylim(98.4, 99.32)
ax3.set_yticks([98.5, 98.9, 99.3])
ax3.set_xlabel("리랭커 평균 지연 (ms/q, 로그 스케일) — T4 1장, KURE-v1 Top-K 후보 → KURE-Reranker-nano", fontsize=9.6)
ax3.set_ylabel("Recall@1 (%) — 전체 90문항", fontsize=10)
ax3.set_title("C. 지연시간–정확도 Pareto: fp32 vs fp16(autocast) × Top-20/10/5 × 배치(한 번에 vs 8개씩)", fontsize=12.5, pad=10)
ax3.grid(alpha=0.25, zorder=0)
handles = [Line2D([0], [0], marker="o", color="w", markerfacecolor=PREC_COLOR["fp32"], markersize=9, label="fp32"),
           Line2D([0], [0], marker="s", color="w", markerfacecolor=PREC_COLOR["fp16"], markersize=9, label="fp16 (autocast)")]
ax3.legend(handles=handles, loc="upper right", fontsize=8.4, frameon=True, facecolor="white",
           edgecolor="#e2e8f0", framealpha=0.95, ncol=2)
for s in ("top", "right"):
    ax3.spines[s].set_visible(False)

fig.suptitle("한국어 청년 정책 문서 검색 V3: 구어체 30문항 · 리랭커 fp16/Top-K 지연 최적화 · 숫자 자격 필터",
             fontsize=15, y=0.972)
grid_base = [r for r in grid if r["config_id"] == "fp32_top20_b20"][0]
q32_after_rank = M["numeric_filter_prototype"]["q32_after"]["gold_rank"]
lc = M.get("lexical_overlap_diagnostic", {})
fig.text(0.008, 0.012,
         f"합성(가상) 데이터 {DS['n_docs']}문서 · 평가 {DS['n_questions']}문항 = 기존 60 + 구어체 30 (gold 문서 중복 0, evidence 전수 assert) · "
         f"질문 토큰-정답문서 겹침 기존 {lc.get('existing60', {}).get('mean_token_overlap_with_gold', '?')} → 구어체 {lc.get('colloquial30', {}).get('mean_token_overlap_with_gold', '?')} · "
         f"V2 기준 fp32·Top-20·1배치 리랭커 {grid_base['rerank_latency_ms']['mean_ms']:.1f} ms → 최속 {rows[0]['config_id']} {rows[0]['rerank_latency_ms']['mean_ms']:.1f} ms · "
         f"Q-32 숫자필터 전 4위 → 후 {q32_after_rank}위 · "
         f"GPU {M['environment']['gpu']} (T4 x2 세션 중 1장) · torch {M['environment']['torch']} · transformers {M['environment']['libs'].get('transformers')} · seed {DS['seed']} · RR = Reranker",
         fontsize=7.6, color="#475569")
out_png = os.path.join(HERE, "out", "results_chart_v3.png")
plt.savefig(out_png)
print("saved", out_png)
