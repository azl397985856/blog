#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
生成《夏普比率：怎么判断一个策略是真好还是运气好》(web3-strategy-metrics.md) 的 3 张示意图。

风格约定与 tools/web3-mev-supply-chain-figs.py 保持一致：
- 配色 #e8554e / #1fa06b / #3d6a99 / #2e3a46，白底，dpi=150，大字号中文标签
- 蒙特卡洛图复用文中模拟：random.seed(2026)，1000 个零期望随机策略，样本 365 天
输出：source/images/web3/sharpe-*.png
运行：python3 tools/web3-strategy-metrics-figs.py
"""
import math
import os
import random
import statistics

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch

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


def annual_sharpe(rets):
    """年化夏普 = 日均值 / 日标准差 × sqrt(365)（与文中公式一致）"""
    return statistics.mean(rets) / statistics.stdev(rets) * math.sqrt(365)


# ---------------------------------------------------------------- fig 1
def fig_montecarlo():
    """1000 个零期望随机策略的夏普分布 + 95 分位线（复用文中 seed=2026 的真实模拟）"""
    random.seed(2026)
    sharps = []
    for _ in range(1000):
        rets = [random.gauss(0, 0.01) for _ in range(365)]
        sharps.append(annual_sharpe(rets))
    sharps.sort()
    p95 = sharps[949]                       # 文中报告的 95 分位（实测 +1.647）
    above_18 = sum(1 for s in sharps if s > 1.8) / 10.0   # 百分比

    fig, ax = plt.subplots(figsize=(10.8, 6.0))
    n, bins, patches = ax.hist(sharps, bins=50, color=BLUE, alpha=0.85,
                               edgecolor="white", lw=0.4, zorder=3)
    # 超过 95 分位的柱子染红：纯运气就能混进的前 5%
    for patch, left in zip(patches, bins[:-1]):
        if left >= p95:
            patch.set_facecolor(RED)
            patch.set_alpha(0.9)

    ax.axvline(0, color=GUIDE, lw=1.2, zorder=1)
    ax.axvline(p95, color=GREEN, lw=2.4, ls="--", zorder=4)
    ax.axvline(1.8, color=RED, lw=2.4, ls="-", zorder=4)

    ymax = n.max() * 1.32
    ax.set_ylim(0, ymax)
    ax.text(p95 - 0.12, ymax * 0.90, f"95 分位 {p95:+.3f}\n（随机策略的及格线）",
            ha="right", fontsize=13.5, color=GREEN, fontweight="bold")
    ax.annotate("夏普 1.8", xy=(1.82, ymax * 0.76), xytext=(0.75, ymax * 0.80),
                fontsize=13.5, color=RED, fontweight="bold", ha="right",
                arrowprops=dict(arrowstyle="-|>", color=RED, lw=1.8))
    ax.text(2.62, ymax * 0.50,
            f"只有 {above_18:.1f}% 的猴子\n蒙进这条线",
            ha="left", fontsize=13, color=RED, fontweight="bold")
    ax.text(-3.45, ymax * 0.86,
            "1000 只猴子掷飞镖：\n每天从均值为 0 的分布里\n抽一个收益率，零 edge",
            ha="left", fontsize=12.5, color=SUB)

    ax.set_xlim(min(bins[0], -1.6), max(bins[-1], 3.4))
    ax.set_xlabel("年化夏普比率（1000 个纯随机策略，样本 365 天）",
                  fontsize=13.5, color=INK)
    ax.set_ylabel("策略个数", fontsize=13.5, color=INK)
    ax.tick_params(labelsize=12, colors=SUB)
    for sname, spine in ax.spines.items():
        spine.set_visible(sname in ("bottom", "left"))
    for key in ("bottom", "left"):
        ax.spines[key].set_color(SUB)
    ax.grid(axis="y", color=GUIDE, lw=0.8)
    ax.set_axisbelow(True)

    ax.set_title("运气能考多高？1000 个零 edge 随机策略的夏普分布（seed=2026）",
                 fontsize=16, color=INK, fontweight="bold", pad=14)
    ax.text(0.5, -0.17,
            "你的策略要跑赢猴群的 95%，才有资格谈“本事”——一年样本的门槛是 1.65",
            transform=ax.transAxes, ha="center", fontsize=13, color=INK,
            fontweight="bold")

    save(fig, "sharpe-montecarlo.png")


# ---------------------------------------------------------------- fig 2
def _nav_path(sigma, seed, target_total):
    """生成一条终值精确等于 target_total 的日净值曲线。

    先抽一段日收益，再给每天的收益统一加一个常数 c，
    用二分法找 c 使净值的终点精确落在 target_total 上——
    加常数只平移均值、不动标准差，所以两条曲线终点相同、波动不同。
    """
    rng = random.Random(seed)
    base = [rng.gauss(0.0, sigma) for _ in range(365)]

    def final_nav(c):
        nav = 1.0
        for r in base:
            nav *= (1 + r + c)
        return nav

    lo, hi = -0.5, 0.5
    for _ in range(80):
        mid = (lo + hi) / 2
        if final_nav(mid) < target_total:
            lo = mid
        else:
            hi = mid
    c = (lo + hi) / 2
    navs, nav = [], 1.0
    for r in base:
        nav *= (1 + r + c)
        navs.append(nav)
    rets = [r + c for r in base]
    return navs, rets


def fig_two_curves():
    """同收益、不同波动的两条资金曲线：夏普为什么惩罚颠簸"""
    target = 1.65                                  # 两条曲线都精确终点 +65%
    calm_navs, calm_rets = _nav_path(0.006, 11, target)
    wild_navs, wild_rets = _nav_path(0.021, 42, target)
    s_calm, s_wild = annual_sharpe(calm_rets), annual_sharpe(wild_rets)

    fig, ax = plt.subplots(figsize=(11.2, 6.2))
    days = list(range(1, 366))
    ax.plot(days, wild_navs, color=RED, lw=2.0, zorder=3,
            label=f"策略 A：坐过山车（年化夏普 ≈ {s_wild:.1f}）")
    ax.plot(days, calm_navs, color=GREEN, lw=2.6, zorder=4,
            label=f"策略 B：匀速爬坡（年化夏普 ≈ {s_calm:.1f}）")
    ax.scatter([365, 365], [wild_navs[-1], calm_navs[-1]],
               color=[RED, GREEN], s=52, zorder=5)
    ax.annotate("终点一样：都是一年 +65%", xy=(365, target + 0.005),
                xytext=(286, 1.99), fontsize=13, color=INK,
                fontweight="bold", ha="center",
                arrowprops=dict(arrowstyle="-|>", color=INK, lw=1.6))
    ax.text(152, 0.82, "同样的收益，A 每天心跳过速\nB 该吃吃该睡睡",
            fontsize=13, color=SUB, ha="center")

    ax.set_xlim(1, 380)
    ax.set_ylim(0.70, 2.10)
    ax.set_xlabel("天数", fontsize=13.5, color=INK)
    ax.set_ylabel("净值（初始 = 1）", fontsize=13.5, color=INK)
    ax.tick_params(labelsize=12, colors=SUB)
    for sname, spine in ax.spines.items():
        spine.set_visible(sname in ("bottom", "left"))
    for key in ("bottom", "left"):
        ax.spines[key].set_color(SUB)
    ax.grid(color=GUIDE, lw=0.8)
    ax.set_axisbelow(True)
    ax.legend(loc="upper left", fontsize=13, frameon=False)

    ax.set_title("收益相同，波动不同：夏普惩罚的是路上的颠簸",
                 fontsize=16, color=INK, fontweight="bold", pad=14)
    ax.text(0.5, -0.155,
            "夏普 = 每承受一份波动换来的收益——终点相同，谁走得稳谁的分数高",
            transform=ax.transAxes, ha="center", fontsize=13, color=INK,
            fontweight="bold")

    save(fig, "sharpe-two-curves.png")


# ---------------------------------------------------------------- fig 3
def fig_drawdown():
    """最大回撤的峰谷示意：历史最高点 -> 之后最低点"""
    # 手工调的一段净值序列：先爬升创新高，再深跌，再修复
    navs = ([1.00, 1.03, 1.06, 1.04, 1.09, 1.13, 1.11, 1.16, 1.20, 1.18,
             1.24, 1.28, 1.26, 1.32, 1.36, 1.34, 1.38, 1.42, 1.40, 1.44,   # 峰值 1.44
             1.36, 1.30, 1.33, 1.24, 1.16, 1.10, 1.05, 1.08, 0.99, 0.94,   # 谷底 0.94
             0.97, 1.02, 0.98, 1.05, 1.10, 1.07, 1.14, 1.19, 1.16, 1.24,
             1.28, 1.26, 1.33, 1.38, 1.42, 1.40, 1.47, 1.52, 1.56, 1.60])
    peak_i = 19                     # 历史最高点下标
    trough_i = 29                   # 之后最低点下标
    peak, trough = navs[peak_i], navs[trough_i]
    mdd = trough / peak - 1

    fig, ax = plt.subplots(figsize=(11.2, 6.0))
    days = list(range(len(navs)))
    ax.plot(days, navs, color=BLUE, lw=2.6, zorder=3)
    ax.plot(days[:peak_i + 1], navs[:peak_i + 1], color=BLUE, lw=2.6, zorder=3)

    # 峰->谷的回撤区间阴影
    ax.fill_between(days[peak_i:trough_i + 1], navs[peak_i:trough_i + 1],
                    peak, color=RED, alpha=0.10, zorder=1)
    ax.hlines(peak, peak_i, trough_i, color=SUB, lw=1.4, ls="--", zorder=2)
    ax.scatter([peak_i, trough_i], [peak, trough], s=80, zorder=5,
               color=[GREEN, RED])

    ax.annotate("历史最高点（记下每一个新高）", xy=(peak_i, peak),
                xytext=(peak_i - 9.5, peak + 0.09), fontsize=13, color=GREEN,
                fontweight="bold",
                arrowprops=dict(arrowstyle="-|>", color=GREEN, lw=1.8))
    ax.annotate("之后最低点（谷底）", xy=(trough_i, trough),
                xytext=(trough_i + 3.5, trough - 0.055), fontsize=13, color=RED,
                fontweight="bold",
                arrowprops=dict(arrowstyle="-|>", color=RED, lw=1.8))
    mid_i = (peak_i + trough_i) / 2
    ax.add_patch(FancyArrowPatch((mid_i + 0.4, peak), (mid_i + 0.4, trough),
                                 arrowstyle="<|-|>", mutation_scale=16,
                                 color=RED, lw=2.0, zorder=4))
    ax.text(mid_i + 1.6, (peak + trough) / 2, f"MDD = {mdd:.0%}",
            fontsize=15, color=RED, fontweight="bold", va="center")

    ax.set_xlim(-1, len(navs) + 4)
    ax.set_ylim(0.80, 1.75)
    ax.set_xticks([])
    ax.set_xlabel("时间（沿净值曲线从左走到右）", fontsize=13, color=INK)
    ax.set_ylabel("净值", fontsize=13.5, color=INK)
    ax.tick_params(axis="y", labelsize=12, colors=SUB)
    for sname, spine in ax.spines.items():
        spine.set_visible(sname in ("bottom", "left"))
    for key in ("bottom", "left"):
        ax.spines[key].set_color(SUB)
    ax.grid(axis="y", color=GUIDE, lw=0.8)
    ax.set_axisbelow(True)

    ax.set_title("最大回撤 MDD：峰谷法——离历史高点最深的那一跌",
                 fontsize=16, color=INK, fontweight="bold", pad=14)
    ax.text(0.5, -0.16,
            "它回答的问题是：这策略最难熬的时候，有多难熬？",
            transform=ax.transAxes, ha="center", fontsize=13, color=INK,
            fontweight="bold")

    save(fig, "sharpe-drawdown.png")


if __name__ == "__main__":
    fig_montecarlo()
    fig_two_curves()
    fig_drawdown()
