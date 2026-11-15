#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
生成《预言机：DeFi 里的价格到底是从哪来的？》(web3-oracle.md) 的 3 张示意图。

风格约定与 tools/chan-kline-gen.py 保持一致：
- matplotlib + Agg、PingFang SC、白底、dpi=150
- 配色：红 #e8554e / 绿 #1fa06b / 蓝 #3d6a99 / 墨 #2e3a46
输出：source/images/web3/oracle-*.png
运行：python3 tools/web3-oracle-figs.py
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch, Rectangle
import os

plt.rcParams["font.sans-serif"] = ["PingFang SC", "Hiragino Sans GB"]
plt.rcParams["axes.unicode_minus"] = False

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                   "..", "source", "images", "web3")
os.makedirs(OUT, exist_ok=True)

RED, GREEN, BLUE, INK = "#e8554e", "#1fa06b", "#3d6a99", "#2e3a46"
SUB, GUIDE = "#7b8794", "#8a93a0"
PANEL_BG = "#f4f6f9"


def save(fig, fname):
    fig.savefig(os.path.join(OUT, fname), dpi=150, facecolor="white",
                bbox_inches="tight")
    plt.close(fig)
    print("saved", fname)


# ---------------------------------------------------- 图一：中位数 vs 平均数
def fig_median_vs_mean():
    # 与文中模拟一完全一致的数据（random.seed(42) 的那组报价）
    quotes = [2002.23, 1992.4, 1996.4, 1995.57, 2003.78,
              2002.83, 8000.0, 1993.39, 1998.75, 1992.48]
    xs = list(range(10))
    mean, median = 2597.78, 1997.58

    fig, ax = plt.subplots(figsize=(9.2, 5.4))

    ax.axhline(2000, color=INK, ls=":", lw=1.6, zorder=2)
    ax.text(-0.35, 2080, "真实价格 2000", fontsize=13, color=INK, zorder=5)

    ax.axhline(mean, color=RED, ls="--", lw=2.2, zorder=2)
    ax.text(-0.35, mean + 110, "平均数 2597.78（被拖偏 +29.89%）",
            fontsize=14, color=RED, zorder=5)

    ax.axhline(median, color=GREEN, ls="-", lw=2.2, zorder=3)
    ax.text(9.35, 2320, "中位数 1997.58（只偏 -0.12%，\n几乎贴着真实价）", ha="right",
            fontsize=14, color=GREEN, zorder=5)

    for i, q in zip(xs, quotes):
        if i == 6:
            ax.scatter([i], [q], s=260, color=RED, marker="X", zorder=4)
        else:
            ax.scatter([i], [q], s=95, color=BLUE, zorder=4)

    ax.annotate("6 号节点叛变：报价 8000\n（真实价的 4 倍）",
                xy=(6.15, 8000), xytext=(2.6, 6900),
                fontsize=13, color=RED,
                arrowprops=dict(arrowstyle="->", color=RED, lw=1.5))

    ax.set_xlim(-0.6, 9.6)
    ax.set_ylim(1800, 8400)
    ax.set_xticks(xs)
    ax.set_xlabel("节点编号", fontsize=13)
    ax.set_ylabel("节点报价（USDC）", fontsize=13)
    ax.tick_params(labelsize=12)
    ax.set_title("10 个报价员里混进 1 个叛徒：平均数被拖飞，中位数几乎无感",
                 fontsize=15.5, color=INK, pad=12)
    ax.grid(axis="y", color="#eef1f5", lw=0.8)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(GUIDE)

    save(fig, "oracle-median-vs-mean.png")


# ---------------------------------------------------- 图二：现货价 vs TWAP
def fig_spot_vs_twap():
    # 与文中模拟二完全一致的设定：30 分钟窗口、12 秒一个区块、攻击块拉到 6000
    BLOCK = 12
    N = 151  # 30 分钟 = 150 个正常块 + 1 个攻击块
    prices = [2000.0] * (N - 1) + [6000.0]
    xs_min = [i * BLOCK / 60 for i in range(N)]

    cum, twap = 0.0, []
    for i, p in enumerate(prices):
        cum += p * BLOCK
        twap.append(cum / ((i + 1) * BLOCK))

    fig, (ax, ax2) = plt.subplots(1, 2, figsize=(12.4, 5.4))

    # 左：全景
    ax.axhline(2000, color=INK, ls=":", lw=1.4, zorder=2)
    ax.text(0.2, 2060, "正常价 2000", fontsize=13, color=INK)

    ax.step(xs_min, prices, where="post", color=RED, lw=2.4, zorder=3,
            label="现货价：攻击块被拉到 6000（+200%）")
    ax.plot(xs_min, twap, color=GREEN, lw=2.8, zorder=4,
            label="30 分钟 TWAP：最终 2026.49（仅 +1.32%）")

    ax.annotate("攻击块：6000", xy=(29.9, 6000), xytext=(23.4, 5350),
                fontsize=13.5, color=RED,
                arrowprops=dict(arrowstyle="->", color=RED, lw=1.5))

    ax.set_xlim(0, 30.5)
    ax.set_ylim(1800, 6600)
    ax.set_xlabel("时间（分钟）", fontsize=13)
    ax.set_ylabel("价格（USDC/ETH）", fontsize=13)
    ax.tick_params(labelsize=12)
    ax.set_title("全景：闪电贷拉盘，现货价原地起飞",
                 fontsize=15, color=INK, pad=12)
    ax.legend(fontsize=11.5, loc="upper left", frameon=False)
    ax.grid(axis="y", color="#eef1f5", lw=0.8)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(GUIDE)

    # 右：放大底部，看 TWAP 到底动没动
    ax2.axhline(2000, color=INK, ls=":", lw=1.4, zorder=2)
    ax2.text(0.3, 2004, "正常价 2000", fontsize=12.5, color=INK)
    ax2.plot(xs_min, twap, color=GREEN, lw=2.8, zorder=4)
    ax2.annotate("TWAP 才爬到 2026.49\n尖刺摊进 30 分钟，几乎没水花",
                 xy=(29.9, twap[-1]), xytext=(10.5, 2018),
                 fontsize=13, color=GREEN,
                 arrowprops=dict(arrowstyle="->", color=GREEN, lw=1.5))
    ax2.set_xlim(0, 30.5)
    ax2.set_ylim(1996, 2032)
    ax2.set_xlabel("时间（分钟）", fontsize=13)
    ax2.set_ylabel("价格（USDC/ETH）", fontsize=13)
    ax2.tick_params(labelsize=12)
    ax2.set_title("放大底部：TWAP 几乎装睡",
                  fontsize=15, color=INK, pad=12)
    ax2.grid(axis="y", color="#eef1f5", lw=0.8)
    ax2.set_axisbelow(True)
    for s in ("top", "right"):
        ax2.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax2.spines[s].set_color(GUIDE)

    save(fig, "oracle-spot-vs-twap.png")


# ---------------------------------------------------- 图三：信使的位置
def fig_position():
    fig, ax = plt.subplots(figsize=(9.8, 5.6))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 6)
    ax.axis("off")

    # 左侧：链下世界
    ax.add_patch(FancyBboxPatch((0.25, 1.15), 2.9, 4.35,
                                boxstyle="round,pad=0.1", fc=PANEL_BG,
                                ec=BLUE, lw=1.6))
    ax.text(1.7, 5.0, "链下世界\n（价格的老家）", ha="center", va="center",
            fontsize=15, color=BLUE, fontweight="bold")
    for j, t in enumerate(["各大交易所报价", "做市商一手行情", "行情聚合商",
                           "现实事件（天气、利率…）"]):
        ax.text(1.7, 4.15 - j * 0.62, "· " + t, ha="center", va="center",
                fontsize=12.5, color=INK)

    # 右侧：没有窗户的会议室
    ax.add_patch(FancyBboxPatch((6.85, 1.15), 2.9, 4.35,
                                boxstyle="round,pad=0.1", fc=PANEL_BG,
                                ec=INK, lw=1.6))
    ax.text(8.3, 5.0, "区块链\n（没有窗户的会议室）", ha="center", va="center",
            fontsize=15, color=INK, fontweight="bold")
    for j, t in enumerate(["借贷协议", "稳定币", "永续合约"]):
        ax.add_patch(FancyBboxPatch((7.55, 3.95 - j * 0.7), 1.5, 0.52,
                                    boxstyle="round,pad=0.05", fc="white",
                                    ec=INK, lw=1.2))
        ax.text(8.3, 4.21 - j * 0.7, t, ha="center", va="center",
                fontsize=12.5, color=INK)
    ax.text(8.3, 1.65, "只认写进链上的数字", ha="center", va="center",
            fontsize=12, color=SUB)

    # 中间：信使（预言机）
    ax.add_patch(Circle((5.0, 4.3), 0.32, fc="white", ec=INK, lw=1.8))
    ax.add_patch(FancyBboxPatch((4.6, 2.95), 0.8, 1.05,
                                boxstyle="round,pad=0.06", fc=BLUE,
                                ec="none", alpha=0.92))
    ax.add_patch(Rectangle((5.42, 3.6), 0.46, 0.32, fc="white", ec=INK, lw=1.3))
    ax.plot([5.42, 5.65, 5.88], [3.92, 3.76, 3.92], color=INK, lw=1.0)
    ax.text(5.0, 2.35, "预言机（信使）", ha="center", va="center",
            fontsize=15, color=INK, fontweight="bold")

    # 信使脚下的“门缝”：纸条 = 一笔交易
    ax.annotate("", xy=(5.75, 1.15), xytext=(4.25, 1.15),
                arrowprops=dict(arrowstyle="-", color=GUIDE, lw=1.2, ls="--"))
    ax.text(5.0, 0.78, "纸条从门缝递进来 = 价格写成一笔交易上链",
            ha="center", va="center", fontsize=12.5, color=SUB)

    # 两支箭头（标签分置箭头上、下方，避开信使）
    ax.add_patch(FancyArrowPatch((3.25, 3.55), (4.45, 3.55),
                                 arrowstyle="-|>", mutation_scale=22,
                                 color=GREEN, lw=2.2))
    ax.text(3.72, 3.95, "取价：多源聚合", ha="center", va="center",
            fontsize=12.5, color=GREEN)
    ax.add_patch(FancyArrowPatch((5.55, 3.55), (6.75, 3.55),
                                 arrowstyle="-|>", mutation_scale=22,
                                 color=RED, lw=2.2))
    ax.text(6.28, 3.1, "递纸条：写上链", ha="center", va="center",
            fontsize=12.5, color=RED)

    ax.text(5.0, 0.18, "信使只负责递消息——消息是真是假、有没有人塞红包，才是这门生意的全部",
            ha="center", va="center", fontsize=13, color=INK)

    save(fig, "oracle-position.png")


if __name__ == "__main__":
    fig_median_vs_mean()
    fig_spot_vs_twap()
    fig_position()
