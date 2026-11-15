#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
生成《MEV 的另一半》(web3-mev-supply-chain.md) 的 2 张示意图。

风格约定与 tools/chan-kline-gen.py 保持一致：
- 配色 #e8554e / #1fa06b / #3d6a99 / #2e3a46，白底，去坐标轴框，dpi=150
输出：source/images/web3/mev-pow-vs-pos.png / mev-supply-chain.png
运行：python3 tools/web3-mev-supply-chain-figs.py
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyBboxPatch, FancyArrowPatch, Rectangle
import os

plt.rcParams["font.sans-serif"] = ["PingFang SC", "Hiragino Sans GB"]
plt.rcParams["axes.unicode_minus"] = False

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                   "..", "source", "images", "web3")
os.makedirs(OUT, exist_ok=True)

RED, GREEN, BLUE, INK = "#e8554e", "#1fa06b", "#3d6a99", "#2e3a46"
SUB, GUIDE = "#7b8794", "#eef1f5"


def save(fig, fname):
    fig.savefig(os.path.join(OUT, fname), dpi=150, facecolor="white",
                bbox_inches="tight")
    plt.close(fig)
    print("saved", fname)


def node(ax, x, y, r, label, face, edge, sub=None, tc="white", fs=13):
    """圆形角色节点 + 居中标签"""
    ax.add_patch(Circle((x, y), r, facecolor=face, edgecolor=edge,
                        lw=2.0, zorder=3))
    if sub:
        ax.text(x, y + r * 0.22, label, ha="center", va="center",
                fontsize=fs, color=tc, fontweight="bold", zorder=4)
        ax.text(x, y - r * 0.30, sub, ha="center", va="center",
                fontsize=fs - 3, color=tc, zorder=4)
    else:
        ax.text(x, y, label, ha="center", va="center",
                fontsize=fs, color=tc, fontweight="bold", zorder=4)


def arrow(ax, x0, y0, x1, y1, color, lw=2.2, style="-|>", ms=18, ls="-"):
    ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1), arrowstyle=style,
                                 mutation_scale=ms, color=color, lw=lw,
                                 linestyle=ls, zorder=2,
                                 shrinkA=0, shrinkB=0))


# ---------------------------------------------------------------- fig 1
def fig_pow_vs_pos():
    fig, axes = plt.subplots(1, 2, figsize=(11.6, 5.4))
    for ax in axes:
        ax.set_xlim(0, 10)
        ax.set_ylim(0, 10)
        ax.set_xticks([])
        ax.set_yticks([])
        for s in ax.spines.values():
            s.set_visible(False)

    # ---- 左：PoW 算力赛跑 ----
    ax = axes[0]
    ax.text(5, 9.4, "PoW：算力赛跑", ha="center", fontsize=18,
            color=INK, fontweight="bold")
    # 区块奖品
    ax.add_patch(FancyBboxPatch((3.4, 6.6), 3.2, 1.7,
                                boxstyle="round,pad=0.12", facecolor="#fdf1f0",
                                edgecolor=RED, lw=2.2, zorder=3))
    ax.text(5.0, 7.75, "下一个块", ha="center", fontsize=14, color=INK,
            fontweight="bold", zorder=4)
    ax.text(5.0, 7.05, "谁先算出哈希谁出块", ha="center", fontsize=10.5,
            color=SUB, zorder=4)
    # 五个矿工
    xs = [1.0, 3.0, 5.0, 7.0, 9.0]
    names = ["矿工A", "矿工B", "矿工C", "矿工D", "矿工E"]
    for x, n in zip(xs, names):
        node(ax, x, 3.0, 0.62, n, "#f8d3d1", RED, tc=INK, fs=10.5)
        ax.text(x, 2.05, "堆算力", ha="center", fontsize=9.5, color=RED)
        arrow(ax, x + (0.0 if x == 5 else (0.35 if x < 5 else -0.35)) * 0, 3.75,
              5.0 + (x - 5.0) * 0.28, 6.45, RED, lw=1.6, ms=13)
    ax.text(5.0, 0.75, "矿工既打包交易又排顺序 —— 想夹你就顺手夹你",
            ha="center", fontsize=11.5, color=RED, fontweight="bold")

    # ---- 右：PoS 押金摇号 ----
    ax = axes[1]
    ax.text(5, 9.4, "PoS：押金 + 摇号轮值", ha="center", fontsize=18,
            color=INK, fontweight="bold")
    # 摇号机
    ax.add_patch(FancyBboxPatch((3.2, 6.9), 3.6, 1.9,
                                boxstyle="round,pad=0.12", facecolor="#eaf1f8",
                                edgecolor=BLUE, lw=2.2, zorder=3))
    ax.text(5.0, 8.3, "每 12 秒摇一次号", ha="center", fontsize=13,
            color=INK, fontweight="bold", zorder=4)
    ax.text(5.0, 7.5, "RANDAO 随机抽一位当值", ha="center", fontsize=10.5,
            color=SUB, zorder=4)
    # 验证者一排
    xs = [1.0, 3.0, 5.0, 7.0, 9.0]
    for i, (x, n) in enumerate(zip(xs, ["验证者1", "验证者2", "验证者3", "验证者4", "验证者5"])):
        chosen = (i == 2)
        if chosen:
            node(ax, x, 4.0, 0.78, "本轮当值", GREEN, "#157a52", tc="white", fs=11.5)
            arrow(ax, 5.0, 6.75, 5.0, 4.95, GREEN, lw=2.6, ms=17)
        else:
            node(ax, x, 4.0, 0.62, n, "#d8e8e2", "#9cc4b6", tc=INK, fs=9.5)
    ax.text(5.0, 2.6, "押 32 ETH 才有资格，作恶罚没押金（slashing）",
            ha="center", fontsize=11, color=SUB)
    ax.text(5.0, 1.9, "别人只负责投票（attest），没抽中就没活干",
            ha="center", fontsize=11.5, color=GREEN, fontweight="bold")
    ax.text(5.0, 0.75, "出块从“算力竞赛”变成“押金岗位”",
            ha="center", fontsize=11.5, color=INK, fontweight="bold")

    save(fig, "mev-pow-vs-pos.png")


# ---------------------------------------------------------------- fig 2
def fig_supply_chain():
    fig, ax = plt.subplots(figsize=(12.4, 5.2))
    ax.set_xlim(0, 12.4)
    ax.set_ylim(0, 10)
    ax.set_xticks([])
    ax.set_yticks([])
    for s in ax.spines.values():
        s.set_visible(False)

    ax.text(6.2, 9.3, "MEV 供应链：四个角色一台戏（PBS）", ha="center",
            fontsize=19, color=INK, fontweight="bold")

    roles = [
        (1.7,  "Searcher", "职业黄牛", "蹲点找 MEV", "造 bundle 原子包", RED),
        (4.6,  "Builder",  "包工头",   "收散活打包", "组“利润最大的区块”", BLUE),
        (7.5,  "Relay",    "担保快递柜", "不站队", "验货、只传报价", "#8a93a0"),
        (10.4, "Validator", "当值房东", "只管收钱", "谁出价高签谁", GREEN),
    ]
    bw, bh, y0 = 2.3, 2.6, 4.0
    for x, en, cn, tag, desc, color in roles:
        ax.add_patch(FancyBboxPatch((x - bw / 2, y0), bw, bh,
                                    boxstyle="round,pad=0.14",
                                    facecolor="#ffffff", edgecolor=color,
                                    lw=2.6, zorder=3))
        tcol = INK if color == "#8a93a0" else color
        ax.text(x, y0 + bh - 0.55, en, ha="center", fontsize=15, color=tcol,
                fontweight="bold", zorder=4)
        ax.text(x, y0 + bh - 1.22, "＝" + cn, ha="center", fontsize=13,
                color=INK, fontweight="bold", zorder=4)
        ax.text(x, y0 + bh - 1.92, desc, ha="center", fontsize=10, color=SUB,
                zorder=4)
        ax.text(x, y0 - 0.5, tag, ha="center", fontsize=11, color=tcol,
                zorder=4)

    # 信息流：箭头走框间空隙，步骤标签抬到方框上方
    steps = ["① bundle 原子包", "② 区块 + 报价 + 哈希", "③ 最高报价（盲盒）"]
    centers = [r[0] for r in roles]
    for x0, x1, lab in zip(centers[:-1], centers[1:], steps):
        arrow(ax, x0 + bw / 2 + 0.12, y0 + bh / 2, x1 - bw / 2 - 0.12,
              y0 + bh / 2, INK, lw=2.4, ms=20)
        ax.text((x0 + x1) / 2, y0 + bh + 0.75, lab, ha="center",
                fontsize=11.5, color=INK, fontweight="bold")

    # 钱流
    ax.add_patch(FancyArrowPatch((1.7, 2.1), (10.4, 2.1), arrowstyle="-|>",
                                 mutation_scale=24, color=GREEN, lw=3.2,
                                 linestyle="--", zorder=2))
    ax.text(6.05, 2.55, "钱流：MEV 大头经“出价”流向 Validator", ha="center",
            fontsize=13, color=GREEN, fontweight="bold")
    ax.text(6.05, 1.35, "Searcher 留 1~1.5 成，Builder 留零头，赢家通吃、输家不亏本金（bundle 原子性）",
            ha="center", fontsize=10.5, color=SUB)
    ax.text(6.2, 0.5, "以前夹你的是一个矿工，现在夹你的是一条流水线",
            ha="center", fontsize=13, color=INK, fontweight="bold")

    save(fig, "mev-supply-chain.png")


# ---------------------------------------------------------------- fig 3


if __name__ == "__main__":
    fig_pow_vs_pos()
    fig_supply_chain()
