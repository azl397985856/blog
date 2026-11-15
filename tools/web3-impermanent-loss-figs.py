#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
生成《无常损失：当 LP 到底亏不亏，把账算清楚》(web3-impermanent-loss.md) 的 3 张示意图。

风格约定与 tools/web3-mev-supply-chain-figs.py 保持一致：
- 配色 #e8554e / #1fa06b / #3d6a99 / #2e3a46，白底，dpi=150，大字号中文标签
输出：source/images/web3/il-*.png
运行：python3 tools/web3-impermanent-loss-figs.py
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import numpy as np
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


def il(r):
    """IL = 2*sqrt(r)/(1+r) - 1，返回百分数"""
    return (2 * np.sqrt(r) / (1 + r) - 1) * 100


# ---------------------------------------------------------------- fig 1
def fig_il_vs_price():
    fig, ax = plt.subplots(figsize=(9.8, 5.8))

    r = np.logspace(np.log10(0.25), np.log10(4.0), 400)
    y = il(r)

    ax.axhline(0, color=SUB, lw=1.2, zorder=2)
    ax.axvline(1.0, color=SUB, lw=1.2, linestyle="--", zorder=2)
    ax.plot(r, y, color=BLUE, lw=3.2, zorder=3)
    ax.fill_between(r, y, 0, color=BLUE, alpha=0.10, zorder=1)

    # 三个锚点：1x 归零、2x -5.7%、4x -20%
    anchors = [
        (1.0, il(1.0), "价格不动\n损失 0", GREEN, (1.28, 3.2)),
        (2.0, il(2.0), "涨 2 倍\n-5.7%", RED, (2.35, -1.8)),
        (4.0, il(4.0), "涨 4 倍\n-20%", RED, (3.1, -13.5)),
        (0.5, il(0.5), "跌一半\n-5.7%", RED, (0.44, 2.6)),
    ]
    for x, yv, label, c, (tx, ty) in anchors:
        ax.scatter([x], [yv], s=90, color=c, zorder=4,
                   edgecolor="white", lw=1.6)
        ax.annotate(label, xy=(x, yv), xytext=(tx, ty),
                    fontsize=13.5, color=c, fontweight="bold",
                    ha="center", arrowprops=dict(arrowstyle="-|>",
                                                 color=c, lw=1.8))

    ax.set_xscale("log")
    ax.set_xticks([0.25, 0.5, 1, 2, 4])
    ax.set_xticklabels(["0.25x", "0.5x", "1x", "2x", "4x"],
                       fontsize=13, color=INK)
    ax.minorticks_off()  # 对数轴的次刻度会冒出 3x10^-1 这类科学计数标签，关掉
    ax.set_xlabel("价格倍数 r（外部价格 ÷ 初始价格，对数轴）",
                  fontsize=13.5, color=INK, labelpad=8)
    ax.set_ylabel("无常损失 IL（%）", fontsize=13.5, color=INK)
    ax.set_ylim(-24, 5)
    ax.grid(axis="y", color=GUIDE, lw=0.8)
    ax.set_axisbelow(True)
    for sname, spine in ax.spines.items():
        spine.set_visible(sname in ("bottom", "left"))
        if spine.get_visible():
            spine.set_color(SUB)
    ax.tick_params(axis="both", labelsize=12, colors=INK, length=0)

    ax.set_title("无常损失的\u201c香蕉图\u201d：IL = 2√r/(1+r) − 1，涨跌对称、两端加速下垂",
                 fontsize=15.5, color=INK, fontweight="bold", pad=14)
    ax.text(0.5, -0.22, "亏损只看偏离幅度、不看方向：涨 2 倍和跌一半，亏得一模一样",
            transform=ax.transAxes, ha="center", fontsize=12, color=SUB)

    save(fig, "il-vs-price.png")


# ---------------------------------------------------------------- fig 2
def fig_hodl_compare():
    fig, ax = plt.subplots(figsize=(9.8, 5.6))

    names = ["投入本金\n（1 ETH + 3000 USDT）",
             "HODL 兑现\n（死拿不动）",
             "LP 兑现\n（在池子里躺过）"]
    vals = [6000.0, 9000.0, 8485.28]
    colors = [SUB, GREEN, RED]

    bars = ax.bar(range(3), vals, width=0.52, color=colors, zorder=3)
    for i, (b, v, c) in enumerate(zip(bars, vals, colors)):
        if i == 2:  # LP 柱的数值标签移到"缺口箱"上方，与 HODL 标签同高对比
            continue
        ax.text(b.get_x() + b.get_width() / 2, v + 130, f"{v:,.2f} USDT",
                ha="center", fontsize=15, color=c, fontweight="bold",
                zorder=4)

    # LP 与 HODL 的差额标注：LP 柱顶加一个虚线"缺口箱"，表示被吃掉的 514.72
    ax.plot([1.4, 2.3], [9000, 9000], color=SUB, lw=1.4, linestyle="--",
            zorder=2)
    ax.add_patch(Rectangle((1.74, 8485.28), 0.52, 9000 - 8485.28,
                           fill=False, edgecolor=RED, lw=1.6,
                           linestyle="--", zorder=3))
    ax.text(2, 9130, "8,485.28 USDT", ha="center", fontsize=15,
            color=RED, fontweight="bold", zorder=4)
    ax.annotate("差额 -514.72\n= 这次的\u201c过路费\u201d", xy=(2.05, 9450),
                xytext=(1.9, 10300), fontsize=13, color=INK,
                fontweight="bold", ha="center",
                arrowprops=dict(arrowstyle="-|>", color=INK, lw=1.6))

    ax.set_xticks(range(3))
    ax.set_xticklabels(names, fontsize=12.5, color=INK)
    ax.set_ylabel("持仓价值（USDT）", fontsize=13, color=SUB)
    ax.set_ylim(0, 11200)
    ax.set_yticks([])
    for sname, spine in ax.spines.items():
        spine.set_visible(sname == "bottom")
    ax.spines["bottom"].set_color(SUB)
    ax.grid(axis="y", color=GUIDE, lw=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(axis="x", length=0)

    ax.set_title("ETH 价格翻倍（3000 → 6000）后的散伙清点：都赚了，但 LP 比 HODL 少一截",
                 fontsize=15, color=INK, fontweight="bold", pad=16)
    ax.text(0.5, -0.26,
            "LP 并没有亏绝对金额（6000 → 8485.28，涨 41.4%），亏的是相对 HODL 的机会成本",
            transform=ax.transAxes, ha="center", fontsize=12, color=SUB)

    save(fig, "il-hodl-compare.png")


# ---------------------------------------------------------------- fig 3
def fig_fee_breakeven():
    fig, ax = plt.subplots(figsize=(9.8, 5.6))

    ratios = ["0.5 倍\n冷清", "1 倍\n一般", "2 倍\n活跃", "5 倍\n火热", "10 倍\n疯狂"]
    days = [38.1, 19.1, 9.5, 3.8, 1.9]

    bars = ax.bar(range(5), days, width=0.56,
                  color=[RED, "#d98a86", "#c8b08e", "#7bb59a", GREEN], zorder=3)
    for b, d in zip(bars, days):
        ax.text(b.get_x() + b.get_width() / 2, d + 0.8, f"{d} 天",
                ha="center", fontsize=15, color=INK, fontweight="bold",
                zorder=4)

    ax.set_xticks(range(5))
    ax.set_xticklabels(ratios, fontsize=12.5, color=INK)
    ax.set_xlabel("日交易量 / TVL（换手率，0.3% 费率，收益率与份额无关）",
                  fontsize=13, color=INK, labelpad=8)
    ax.set_ylabel("填平 5.72% 无常损失所需天数", fontsize=13, color=SUB)
    ax.set_ylim(0, 45)
    ax.set_yticks([])
    for sname, spine in ax.spines.items():
        spine.set_visible(sname == "bottom")
    ax.spines["bottom"].set_color(SUB)
    ax.grid(axis="y", color=GUIDE, lw=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(axis="x", length=0)

    ax.set_title("流水填房租：换手率翻几倍，填坑时间缩几倍",
                 fontsize=15, color=INK, fontweight="bold", pad=16)
    ax.text(0.5, -0.28,
            "冷清池子要等一个多月，而行情可能一周就走完了——热门池子 2 天填平，这才叫手续费追上波动",
            transform=ax.transAxes, ha="center", fontsize=12, color=SUB)

    save(fig, "il-fee-breakeven.png")


if __name__ == "__main__":
    fig_il_vs_price()
    fig_hodl_compare()
    fig_fee_breakeven()
