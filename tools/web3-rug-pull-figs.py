#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
生成《上新币之前，先做这五项检查》(web3-rug-pull.md) 的 3 张示意图。

风格约定与 tools/web3-mev-supply-chain-figs.py 保持一致：
- 配色 #e8554e / #1fa06b / #3d6a99 / #2e3a46，白底，去坐标轴框，dpi=150
- 图中数字全部取自文中的三段 Python 模拟（LULU / PIPI 均为虚构币种）
输出：source/images/web3/rug-*.png
运行：python3 tools/web3-rug-pull-figs.py
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyBboxPatch, Rectangle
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


# ---------------------------------------------------------------- fig 1
def fig_holders_concentration():
    """健康 vs rug 前夕的持仓集中度对比（数据来自文中持仓集中度模拟）"""
    lulu = [6.8, 5.9, 5.2, 4.6, 4.1, 3.7, 3.3, 3.0, 2.8, 2.6]
    pipi = [41.5, 13.8, 5.5, 4.2, 3.5, 2.8, 2.4, 2.0, 1.8, 1.6]

    fig, axes = plt.subplots(1, 2, figsize=(12.0, 5.4))

    panels = [
        (axes[0], lulu, "虚构的 LULU 币（健康样本）", GREEN,
         "Top10 合计 42.0%    HHI = 228",
         "筹码分散：没有人能一口吞掉盘面"),
        (axes[1], pipi, "虚构的 PIPI 币（rug 前夕）", RED,
         "Top10 合计 79.1%    HHI = 2008",
         "头号地址 41.5%，疑似开发者钱包"),
    ]

    for ax, data, title, color, headline, sub in panels:
        ax.set_xlim(0, 10.6)
        ax.set_ylim(0, 47)
        ax.set_xticks([])
        ax.set_yticks([])
        for s in ax.spines.values():
            s.set_visible(False)

        ax.text(5.3, 44.6, title, ha="center", fontsize=16.5,
                color=INK, fontweight="bold")

        x = range(1, 11)
        for i, v in enumerate(data):
            is_top1 = (i == 0)
            fc = color if not is_top1 else "#c13a34" if color == RED else color
            ax.add_patch(Rectangle((x[i] - 0.36, 0), 0.72, v,
                                   facecolor=fc, edgecolor="white", lw=0.8,
                                   zorder=3))
            ax.text(x[i], v + 1.1, f"{v}%", ha="center", fontsize=9.5,
                    color=fc, fontweight="bold", zorder=4)

        ax.text(5.3, 37.5, headline, ha="center", fontsize=13.5,
                color=color, fontweight="bold", zorder=4)
        ax.text(5.3, 34.6, sub, ha="center", fontsize=11.5, color=SUB,
                zorder=4)
        ax.set_xticks(list(x))
        ax.set_xticklabels([f"Top{i}" for i in x], fontsize=10, color=SUB)
        ax.tick_params(axis="x", length=0)
        ax.spines["bottom"].set_visible(False)

    fig.suptitle("持仓集中度对比：同一个盘，两种命运（模拟数据，Top10 前十地址持仓占比）",
                 fontsize=17, color=INK, fontweight="bold", y=1.02)
    fig.text(0.5, -0.045,
             "HHI 口径：< 500 健康 / 500~1000 警惕 / > 1000 危险 —— "
             "就像一个小区大部分房源握在一个人手里，他哪天抛售，房价当场给你看",
             ha="center", fontsize=12, color=SUB)

    save(fig, "rug-holders-concentration.png")


# ---------------------------------------------------------------- fig 2
def fig_sell_tax():
    """卖出税模拟：买入 1000 USDT，三种场景到手多少（数据来自文中模拟）"""
    scenarios = [
        ("场景一：卖出税 5%（温和税）", 950.00, 50.00, "慢性毒药", GREEN),
        ("场景二：卖出税 95%（明抢）", 50.00, 950.00, "当场处决", RED),
        ("场景三：双边各 5%，往返 5 次\n共过 10 次闸", 598.74, 401.26, "磨掉 40.1%", "#c13a34"),
    ]

    fig, ax = plt.subplots(figsize=(11.6, 6.2))
    ax.set_xlim(0, 3.6)
    ax.set_ylim(0, 132)
    ax.set_xticks([])
    ax.set_yticks([0, 25, 50, 75, 100])
    ax.set_yticklabels(["0", "250", "500", "750", "1000 USDT"],
                       fontsize=10.5, color=SUB)
    ax.tick_params(axis="y", length=0)
    for sname, spine in ax.spines.items():
        spine.set_visible(sname == "bottom")
    ax.spines["bottom"].set_color(SUB)
    ax.grid(axis="y", color=GUIDE, lw=0.8)
    ax.set_axisbelow(True)

    ax.text(1.8, 127, "卖出税模拟：投入 1000 USDT，到手多少？（模拟数据）",
            ha="center", fontsize=17, color=INK, fontweight="bold")

    for i, (name, net, tax, tag, color) in enumerate(scenarios):
        cx = 0.7 + i * 1.15
        net_pct = net / 10.0     # 1000 USDT -> 100 高度
        tax_pct = tax / 10.0
        # 底座：买入的 1000（浅灰幽灵柱）
        ax.add_patch(Rectangle((cx - 0.30, 0), 0.60, 100,
                               facecolor=GUIDE, edgecolor="white", lw=0.8,
                               zorder=2))
        # 磨损部分（浅红，叠在底座上）
        ax.add_patch(Rectangle((cx - 0.30, net_pct), 0.60, tax_pct,
                               facecolor="#f6d3d1", edgecolor=RED, lw=0,
                               zorder=3))
        # 到手部分（主体）
        ax.add_patch(Rectangle((cx - 0.30, 0), 0.60, net_pct,
                               facecolor=color, edgecolor="white", lw=0.8,
                               zorder=4))
        # 场景名 + 一句话点评（两行标题时点评随之下移）
        ax.text(cx, 119.5, name, ha="center", va="top", fontsize=12.5,
                color=INK, fontweight="bold")
        tag_y = 104.5 if "\n" in name else 112.5
        ax.text(cx, tag_y, tag, ha="center", va="top", fontsize=12.5,
                color=color, fontweight="bold")
        # 到手金额：柱子够高写柱内，太矮写在磨损带上
        if net_pct >= 12:
            ax.text(cx, net_pct / 2, f"到手 {net:.2f}", ha="center",
                    va="center", fontsize=14.5, color="white",
                    fontweight="bold", zorder=5)
        else:
            ax.text(cx, net_pct + 4.5, f"到手 {net:.2f}", ha="center",
                    va="center", fontsize=14.5, color=color,
                    fontweight="bold", zorder=5)
        # 磨损金额：磨损带够高写带内，太细写在柱顶上方
        if tax_pct >= 15:
            ax.text(cx, net_pct + tax_pct / 2, f"磨损 {tax:.2f}",
                    ha="center", va="center", fontsize=11.5,
                    color="#a02d27", zorder=5)
        else:
            ax.text(cx, 103.5, f"磨损 {tax:.2f}", ha="center",
                    va="bottom", fontsize=11.5, color="#a02d27", zorder=5)

    fig.text(0.5, -0.05,
             "买入时店员满脸堆笑，卖出时老板直接抢 —— 税是按过闸次数复利收的，"
             "不是按你持有的时间",
             ha="center", fontsize=12.5, color=RED, fontweight="bold")

    save(fig, "rug-sell-tax.png")


# ---------------------------------------------------------------- fig 3
def fig_checklist():
    """五项买前检查清单卡片（纯排版图）"""
    items = [
        ("1", "流动性安全", "押金押在中介手里，才退不回去",
         "LP 锁仓或烧毁了吗？没锁没烧 = 跑路按钮还没按", GREEN),
        ("2", "合约权限", "房东偷偷配了你的门钥匙",
         "源码搜 onlyOwner / mint / blacklist / setTax；未开源直接红旗", RED),
        ("3", "卖出模拟", "买房前先试着转手一次",
         "检测器扫一遍，小号真买真卖：买得起不算数，卖得掉才算数", BLUE),
        ("4", "持仓分布", "一个小区大部分房源握在一个人手里",
         "Top10 > 70% 告别；头号地址 > 20% 把刀递给对方；排除池子地址再看", "#c13a34"),
        ("5", "团队背景", "相亲对象连身份证都不敢给你看",
         "GitHub / 域名“工龄”、审计出报告方与 scope、热度 ≠ 安全", "#8a93a0"),
    ]

    fig, ax = plt.subplots(figsize=(11.4, 7.8))
    ax.set_xlim(0, 11.4)
    ax.set_ylim(0, 7.8)
    ax.set_xticks([])
    ax.set_yticks([])
    for s in ax.spines.values():
        s.set_visible(False)

    ax.text(5.7, 7.25, "上新币之前，先做这五项检查", ha="center",
            fontsize=20, color=INK, fontweight="bold")
    ax.text(5.7, 6.78, "五分钟用户侧体检 · 过滤 80% 明晃晃的坑 · DYOR",
            ha="center", fontsize=12.5, color=SUB)

    y0, ch, gap = 5.62, 1.02, 0.16
    for i, (num, title, metaphor, tip, color) in enumerate(items):
        y = y0 - i * (ch + gap)
        ax.add_patch(FancyBboxPatch((0.6, y), 10.2, ch,
                                    boxstyle="round,pad=0.06",
                                    facecolor="white", edgecolor=color,
                                    lw=2.2, zorder=3))
        ax.add_patch(Circle((1.35, y + ch / 2), 0.30, facecolor=color,
                            edgecolor="white", lw=0, zorder=4))
        ax.text(1.35, y + ch / 2, num, ha="center", va="center",
                fontsize=15, color="white", fontweight="bold", zorder=5)
        ax.text(1.95, y + ch - 0.33, f"检查{num} · {title}", ha="left",
                va="center", fontsize=14.5, color=color,
                fontweight="bold", zorder=5)
        ax.text(4.75, y + ch - 0.33, f"＝ {metaphor}", ha="left",
                va="center", fontsize=12.5, color=INK, zorder=5)
        ax.text(1.95, y + 0.33, tip, ha="left", va="center",
                fontsize=11.5, color=SUB, zorder=5)

    ax.text(5.7, 0.42, "清单一再升级，骗局也在升级：锁仓可作假、审计可伪造、"
                       "卖出模拟可设白名单 —— 清单降低风险，不消除风险",
            ha="center", fontsize=11.5, color=RED)

    save(fig, "rug-checklist.png")


if __name__ == "__main__":
    fig_holders_concentration()
    fig_sell_tax()
    fig_checklist()
