#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
生成《Gas：链上一切行为的价格标签》(web3-gas.md) 的 3 张示意图。

风格约定与 tools/chan-kline-gen.py 保持一致：
- matplotlib + Agg，PingFang SC，dpi=150，白底简洁
- 配色：#e8554e / #1fa06b / #3d6a99 / #2e3a46
- 数字全部取自文中 Python 模拟的真实输出：
  * 费用构成：base fee 15 gwei + priority fee 1 gwei，ETH = $3000
  * base fee 曲线：30M 上限 / 15M 目标，12 个区块由同一公式现算
输出：source/images/web3/gas-*.png
运行：python3 tools/web3-gas-figs.py
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from matplotlib.ticker import FuncFormatter
import os

plt.rcParams["font.sans-serif"] = ["PingFang SC", "Hiragino Sans GB"]
plt.rcParams["axes.unicode_minus"] = False

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                   "..", "source", "images", "web3")
os.makedirs(OUT, exist_ok=True)

RED, GREEN, BLUE, INK = "#e8554e", "#1fa06b", "#3d6a99", "#2e3a46"
SUB, GUIDE = "#7b8794", "#8a93a0"


def save(fig, fname):
    fig.savefig(os.path.join(OUT, fname), dpi=150, facecolor="white",
                bbox_inches="tight")
    plt.close(fig)
    print("saved", fname)


# ------------------------------------------------- 1. 一笔交易的费用构成
def fig_fee_structure():
    # 文中模拟参数：base fee 15 gwei，priority fee 1 gwei，ETH = $3000
    base_fee_gwei, tip_gwei, eth_price = 15, 1, 3000.0
    ops = [("ETH 转账", 21000), ("approve 授权", 46000), ("ERC-20 转账", 65000)]
    # 文中输出的真实美元总额（gasUsed × 16 gwei / 1e9 × 3000）
    totals_usd = ["$1.01", "$2.21", "$3.12"]

    base_eth = [g * base_fee_gwei / 1e9 for _, g in ops]   # 烧掉的部分
    tip_eth = [g * tip_gwei / 1e9 for _, g in ops]         # 给验证者的部分

    fig, ax = plt.subplots(figsize=(8.6, 5.2))
    xs = range(len(ops))
    ax.bar(xs, base_eth, width=0.52, color=RED, zorder=3,
           label="base fee（协议收走，直接烧毁）")
    ax.bar(xs, tip_eth, width=0.52, bottom=base_eth, color=BLUE, zorder=3,
           label="priority fee（小费，给验证者）")

    for i, (name, gas) in enumerate(ops):
        # 红段内部：烧掉的 ETH 量
        ax.text(i, base_eth[i] / 2, f"烧掉\n{base_eth[i]:.6f}",
                ha="center", va="center", color="white",
                fontsize=10.5, fontweight="bold", zorder=4)
        # 蓝条上方：小费量 + 美元总额
        top = base_eth[i] + tip_eth[i]
        ax.text(i, top + 0.000045, f"小费 {tip_eth[i]:.6f}",
                ha="center", va="bottom", color=BLUE, fontsize=10)
        ax.text(i, top + 0.00017, totals_usd[i], ha="center", va="bottom",
                color=INK, fontsize=13.5, fontweight="bold")

    ax.set_xticks(list(xs))
    ax.set_xticklabels([f"{n}\n{g:,} gas" for n, g in ops], fontsize=11,
                       color=INK)
    ax.set_ylabel("费用（ETH）", fontsize=11.5, color=INK)
    ax.set_ylim(0, 0.00136)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:.4f}"))
    ax.tick_params(colors=SUB)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(GUIDE)
    ax.grid(axis="y", color="#eef1f5", lw=0.8)
    ax.set_axisbelow(True)
    ax.legend(loc="upper left", fontsize=10.5, frameon=False)
    ax.set_title("一笔 gas 账单的去向：大头烧掉，小头给验证者",
                 fontsize=14, color=INK, pad=12)
    ax.set_xlabel("计价：base fee 15 gwei + priority fee 1 gwei，ETH = $3000",
                  fontsize=9.5, color=SUB, labelpad=10)
    save(fig, "gas-fee-structure.png")


# ------------------------------------------------- 2. base fee 随拥堵升降
def fig_basefee_curve():
    # 与文中模拟完全一致的公式：30M 上限 / 15M 目标 / 分母 8
    GAS_LIMIT, DENOM = 30_000_000, 8
    target = GAS_LIMIT // 2
    script = [("拥挤", GAS_LIMIT)] * 5 + [("空闲", 0)] * 3 + \
             [("平稳", target)] * 4
    fees, base_fee = [], 30.0
    for _, used in script:
        fees.append(base_fee)
        base_fee = base_fee * (1 + (used - target) / target / DENOM)

    xs = list(range(1, len(fees) + 1))
    fig, ax = plt.subplots(figsize=(9.4, 5.2))

    # 三个场景的底色分区
    ax.axvspan(0.5, 5.5, color=RED, alpha=0.10)
    ax.axvspan(5.5, 8.5, color=GREEN, alpha=0.10)
    ax.axvspan(8.5, 12.5, color=BLUE, alpha=0.08)
    for x0, x1, label, color in [
            (0.5, 5.5, "连续满块 30M（拥挤）", "#c13a34"),
            (5.5, 8.5, "空块 0 gas（空闲）", "#157a52"),
            (8.5, 12.5, "15M = 目标（平稳）", BLUE)]:
        ax.text((x0 + x1) / 2, 58.6, label, ha="center", va="top",
                fontsize=10, color=color, fontweight="bold")

    ax.plot(xs, fees, color=INK, lw=2, zorder=3)
    ax.plot(xs, fees, "o", color=BLUE, ms=6.5, mec="white", mew=1.2, zorder=4)

    # 每个点的数值标签（平稳段数值相同，只标第一个；下坡段放点左下避让斜线）
    for i, (x, y) in enumerate(zip(xs, fees)):
        if 9 < x <= 12:
            continue
        if x in (7, 8, 9):
            ax.text(x - 0.15, y - 2.2, f"{y:.2f}", ha="right", va="top",
                    fontsize=8.8, color=SUB, zorder=5)
        elif x == 6:
            ax.text(x + 0.18, y, f"{y:.2f}", ha="left", va="center",
                    fontsize=8.8, color=SUB, zorder=5)
        else:
            ax.text(x, y + 1.4, f"{y:.2f}", ha="center",
                    fontsize=8.8, color=SUB, zorder=5)

    # 涨跌标注
    ax.annotate("每块最多 +12.5%", xy=(4.5, (fees[3] + fees[4]) / 2),
                xytext=(2.1, 50), fontsize=11, color="#c13a34",
                fontweight="bold",
                arrowprops=dict(arrowstyle="->", color="#c13a34", lw=1.4))
    ax.annotate("每块最多 -12.5%", xy=(6.5, (fees[5] + fees[6]) / 2),
                xytext=(7.3, 53), fontsize=11, color="#157a52",
                fontweight="bold",
                arrowprops=dict(arrowstyle="->", color="#157a52", lw=1.4))
    ax.text(10.5, 33.2, "用量 = 目标，价格冻结", ha="center",
            fontsize=10.5, color=BLUE)

    ax.set_xticks(xs)
    ax.set_xlabel("区块序号（每块约 12 秒）", fontsize=11.5, color=INK)
    ax.set_ylabel("base fee（gwei）", fontsize=11.5, color=INK)
    ax.set_ylim(26, 60)
    ax.set_xlim(0.5, 12.5)
    ax.tick_params(colors=SUB)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(GUIDE)
    ax.grid(axis="y", color="#eef1f5", lw=0.8)
    ax.set_axisbelow(True)
    ax.set_title("base fee 的变化：连续满块每块 +12.5%，空块 -12.5%，平稳后冻结",
                 fontsize=13.5, color=INK, pad=26)
    save(fig, "gas-basefee-curve.png")


# ------------------------------------------------- 3. 常见操作耗量对比
def fig_ops_cost():
    items = [("SSTORE\n写 1 个存储槽", 20000, INK),
             ("ETH 转账", 21000, GREEN),
             ("approve\n授权", 46000, BLUE),
             ("ERC-20 转账", 65000, RED)]
    names = [n for n, _, _ in items]
    vals = [v for _, v, _ in items]
    colors = [c for _, _, c in items]

    fig, ax = plt.subplots(figsize=(8.6, 5.0))
    xs = range(len(items))
    ax.bar(xs, vals, width=0.55, color=colors, zorder=3)
    for x, v in zip(xs, vals):
        ax.text(x, v + 1300, f"{v:,}", ha="center", va="bottom",
                fontsize=12.5, color=INK, fontweight="bold")

    # 转账基准线 + 左上角注释（避开柱体）
    ax.axhline(21000, color=GUIDE, lw=1.1, ls="--", zorder=2)
    ax.text(0.02, 0.975,
            "注意口径：SSTORE 是单条指令的价格；\n其余三根是整笔交易的总账单\n（一笔 ERC-20 转账 = 多次 SSTORE 叠加）\n对比：EVM 加法指令 ADD 只要 3 gas",
            transform=ax.transAxes, ha="left", va="top",
            fontsize=10, color=SUB, linespacing=1.7)

    ax.set_xticks(list(xs))
    ax.set_xticklabels(names, fontsize=11, color=INK)
    ax.set_ylabel("gas 耗量", fontsize=11.5, color=INK)
    ax.set_ylim(0, 73000)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:,.0f}"))
    ax.tick_params(colors=SUB)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(GUIDE)
    ax.grid(axis="y", color="#eef1f5", lw=0.8)
    ax.set_axisbelow(True)
    ax.set_title("常见链上操作的耗量：整笔交易里，ERC-20 转账最贵（贵在多次写存储）",
                 fontsize=13.5, color=INK, pad=12)
    save(fig, "gas-ops-cost.png")


if __name__ == "__main__":
    fig_fee_structure()
    fig_basefee_curve()
    fig_ops_cost()
