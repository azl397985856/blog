#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
生成《合约安全审计入门》(web3-security-audit.md) 的 3 张示意图。

风格约定与 tools/web3-mev-supply-chain-figs.py 保持一致：
- 配色 #e8554e / #1fa06b / #3d6a99 / #2e3a46，白底，去坐标轴框，dpi=150
输出：source/images/web3/audit-*.png
运行：python3 tools/web3-security-audit-figs.py
"""
import math

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyBboxPatch, FancyArrowPatch, Polygon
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


def blank_ax(ax, xmax, ymax):
    ax.set_xlim(0, xmax)
    ax.set_ylim(0, ymax)
    ax.set_xticks([])
    ax.set_yticks([])
    for s in ax.spines.values():
        s.set_visible(False)


def arrow(ax, x0, y0, x1, y1, color, lw=2.2, ms=18, ls="-"):
    ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1), arrowstyle="-|>",
                                 mutation_scale=ms, color=color, lw=lw,
                                 linestyle=ls, zorder=2, shrinkA=0, shrinkB=0))


def check_mark(ax, x, y, r=0.17):
    """绿色圆底 + 白色对勾"""
    ax.add_patch(Circle((x, y), r, facecolor=GREEN, edgecolor="#157a52",
                        lw=1.4, zorder=4))
    ax.plot([x - r * 0.45, x - r * 0.10, x + r * 0.50],
            [y + 0.00, y - r * 0.42, y + r * 0.48],
            color="white", lw=2.2, solid_capstyle="round", zorder=5)


def mine(ax, x, y, r=0.20, color=RED):
    """地雷：圆球 + 八根引信刺"""
    for k in range(8):
        ang = k * math.pi / 4
        ax.plot([x + r * 0.85 * math.cos(ang),
                 x + r * 1.85 * math.cos(ang)],
                [y + r * 0.85 * math.sin(ang),
                 y + r * 1.85 * math.sin(ang)],
                color=color, lw=1.8, solid_capstyle="round", zorder=4)
    ax.add_patch(Circle((x, y), r, facecolor=color, edgecolor="#c13a34",
                        lw=1.6, zorder=5))
    ax.add_patch(Circle((x - r * 0.3, y + r * 0.3), r * 0.22,
                        facecolor="white", edgecolor="none", zorder=6))


# ---------------------------------------------------------------- fig 1
def fig_pipeline():
    fig, ax = plt.subplots(figsize=(12.8, 5.6))
    blank_ax(ax, 12.8, 10)

    ax.text(6.4, 9.35, "一次审计是怎么跑的：四步流水线", ha="center",
            fontsize=19, color=INK, fontweight="bold")
    ax.text(6.4, 8.55, "输入：特定版本的合约代码 · 时间盒一到四周",
            ha="center", fontsize=12, color=SUB)

    steps = [
        (2.05, "静态分析", "机器粗筛 ＝ CT 扫描", "Slither 扫已知模式\n秒级出粗筛清单", BLUE),
        (5.15, "人工审查", "老医生问诊 ＝ 费用大头", "业务逻辑、经济模型\n组合场景，全靠人想", RED),
        (8.25, "报告分级", "体检报告式定级", "每条发现带一个标签\nCritical → Informational", "#8a93a0"),
        (11.35, "修复确认", "复诊，验证补丁", "复核修复项标 mitigated\n未修条目留在报告里", GREEN),
    ]
    bw, bh, y0 = 2.62, 3.0, 4.15
    for i, (x, title, equiv, desc, color) in enumerate(steps):
        ax.add_patch(FancyBboxPatch((x - bw / 2, y0), bw, bh,
                                    boxstyle="round,pad=0.14",
                                    facecolor="#ffffff", edgecolor=color,
                                    lw=2.6, zorder=3))
        ax.text(x, y0 + bh - 0.62, title, ha="center", fontsize=15.5,
                color=color, fontweight="bold", zorder=4)
        ax.text(x, y0 + bh - 1.42, equiv, ha="center", fontsize=12,
                color=INK, fontweight="bold", zorder=4)
        ax.text(x, y0 + bh - 2.22, desc, ha="center", fontsize=9.8,
                color=SUB, zorder=4)
        ax.text(x, y0 - 0.45, f"第 {i + 1} 步", ha="center", fontsize=11,
                color=color, fontweight="bold", zorder=4)

    labels = ["可疑模式清单", "汇总成发现（finding）", "项目方提交修复补丁"]
    centers = [s[0] for s in steps]
    for x0, x1, lab in zip(centers[:-1], centers[1:], labels):
        arrow(ax, x0 + bw / 2 + 0.12, y0 + bh / 2, x1 - bw / 2 - 0.12,
              y0 + bh / 2, INK, lw=2.4, ms=20)
        ax.text((x0 + x1) / 2, y0 + bh + 0.62, lab, ha="center",
                fontsize=11, color=INK, fontweight="bold")

    ax.text(6.4, 3.0, "机器先筛、人再判断：CT 扫描 + 老医生问诊，缺一不可",
            ha="center", fontsize=13, color=INK, fontweight="bold")
    ax.text(6.4, 2.15, "CT 只认得影像上见过的病；业务逻辑的怪病，机器看不出来",
            ha="center", fontsize=10.5, color=SUB)
    ax.text(6.4, 1.05, "审计是时间盒内的抽检，不是保险单——体检报告不能保证你一年不生病",
            ha="center", fontsize=13, color=RED, fontweight="bold")

    save(fig, "audit-pipeline.png")


# ---------------------------------------------------------------- fig 2
def fig_severity():
    fig, ax = plt.subplots(figsize=(13.4, 6.6))
    blank_ax(ax, 12.6, 10)
    ax.set_xlim(-2.6, 12.6)

    ax.text(5.0, 9.5, "severity 五级金字塔：越往塔尖，越要命", ha="center",
            fontsize=19, color=INK, fontweight="bold")

    cx, apex_y, base_y, half_base = 4.6, 8.9, 3.0, 3.5
    bands = [
        ("Critical",      "#e8554e", "#c93f39", "资金现在就能被偷，几乎无需前置条件", "＝体检报告上的“立刻住院”", "white"),
        ("High",          "#ec7d5f", "#d0603f", "触发条件现实可行，损失概率高",       "＝“尽快就诊”——钥匙挂在门上", "white"),
        ("Medium",        "#f2a488", "#d98b4f", "特定条件下造成有限损失或功能受限",   "＝“定期复查”——窗户没关，得费劲爬", "white"),
        ("Low",           "#f7cbb8", "#d9a17c", "偏离最佳实践，存在间接风险",         "＝“注意生活习惯”——猫眼装反了", INK),
        ("Informational", "#d9dee4", "#a9b2bc", "建议与风格提示",                     "＝医生的唠叨——把花盆挪一挪", INK),
    ]
    bh = (apex_y - base_y) / len(bands)

    for i, (name, face, edge, meaning, health, mtc) in enumerate(bands):
        top_y = apex_y - i * bh
        bot_y = apex_y - (i + 1) * bh
        hw_top = half_base * (apex_y - top_y) / (apex_y - base_y)
        hw_bot = half_base * (apex_y - bot_y) / (apex_y - base_y)
        ax.add_patch(Polygon([(cx - hw_top, top_y), (cx + hw_top, top_y),
                              (cx + hw_bot, bot_y), (cx - hw_bot, bot_y)],
                             facecolor=face, edgecolor="white", lw=1.6,
                             zorder=3))
        yc = (top_y + bot_y) / 2
        # 左侧：等级名，贴着金字塔斜边排
        ax.text(cx - hw_bot - 0.18, yc, name, ha="right", va="center",
                fontsize=13.5, color=edge, fontweight="bold", zorder=4)
        # 右侧：一句“意味着什么” + 体检话术
        ax.plot([cx + hw_bot + 0.12, 7.75], [yc, yc], color="#c9ced6",
                lw=1.0, linestyle=":", zorder=2)
        ax.text(7.95, yc + 0.26, meaning, ha="left", va="center",
                fontsize=12.5, color=INK, fontweight="bold", zorder=4)
        ax.text(7.95, yc - 0.34, health, ha="left", va="center",
                fontsize=10.5, color=SUB, zorder=4)

    arrow(ax, -2.0, 3.0, -2.0, 8.9, SUB, lw=2.0, ms=15)
    ax.text(-2.25, 5.95, "严重度", ha="center", va="center", rotation=90,
            fontsize=12, color=SUB, fontweight="bold")

    ax.text(5.0, 1.85, "读报告先扫塔尖：只要存在未修复的 Critical，剩下的都不用看了",
            ha="center", fontsize=13, color=INK, fontweight="bold")
    ax.text(5.0, 0.95, "同一条发现，不同公司可能差一档定级——看分布，别抠单个标签",
            ha="center", fontsize=10.5, color=SUB)

    save(fig, "audit-severity.png")


# ---------------------------------------------------------------- fig 3
def fig_scope():
    fig, ax = plt.subplots(figsize=(12.4, 6.0))
    blank_ax(ax, 12.4, 10)

    ax.text(6.2, 9.4, "Scope：体检套餐里没包含的器官 ＝ 没查", ha="center",
            fontsize=18, color=INK, fontweight="bold")

    # ---- 左：审了的合约 ----
    ax.add_patch(FancyBboxPatch((0.7, 2.7), 4.9, 5.6,
                                boxstyle="round,pad=0.14",
                                facecolor="#e9f3ee", edgecolor=GREEN,
                                lw=2.6, zorder=2))
    ax.text(3.15, 7.65, "审了的合约（Scope 内）", ha="center", fontsize=15,
            color="#157a52", fontweight="bold", zorder=4)
    for j, item in enumerate(["Token.sol", "Pool.sol", "OracleRouter.sol"]):
        y = 6.55 - j * 0.85
        check_mark(ax, 1.55, y)
        ax.text(1.95, y, item, ha="left", va="center", fontsize=12.5,
                color=INK, zorder=4)
    ax.text(3.15, 3.75, "commit a1b2c3d · 部署地址已对表", ha="center",
            fontsize=10.5, color=SUB, zorder=4)
    ax.text(3.15, 3.15, "套餐内的器官，都查过了", ha="center", fontsize=10.5,
            color=GREEN, fontweight="bold", zorder=4)

    # ---- 中：Scope 边界 ----
    ax.plot([6.15, 6.15], [2.9, 8.1], color=SUB, lw=1.6, linestyle="--",
            zorder=1)
    ax.text(6.15, 8.55, "审计边界（Scope）", ha="center", fontsize=10.5,
            color=SUB)

    # ---- 右：没审的合约（雷区） ----
    ax.add_patch(FancyBboxPatch((6.7, 2.7), 5.1, 5.6,
                                boxstyle="round,pad=0.14",
                                facecolor="#fdf1f0", edgecolor=RED,
                                lw=2.6, zorder=2))
    ax.text(9.25, 7.65, "没审的合约（Scope 外）", ha="center", fontsize=15,
            color=RED, fontweight="bold", zorder=4)
    mines = [
        (8.0, 6.45, "VaultV2.sol", "审计之后新加的函数"),
        (10.7, 6.2, "Staking.sol", "第三方合约，没进套餐"),
        (9.3, 4.7, "? ? ?", "你不知道还有什么"),
    ]
    for mx, my, name, note in mines:
        mine(ax, mx, my)
        ax.text(mx, my - 0.62, name, ha="center", fontsize=11,
                color=RED, fontweight="bold", zorder=4)
        ax.text(mx, my - 1.02, note, ha="center", fontsize=9,
                color=SUB, zorder=4)

    ax.text(6.2, 1.8, "范围之外的部分等于裸奔：Euler 就死在这——审的是旧版，出事的是审计后新加的函数",
            ha="center", fontsize=12.5, color=INK, fontweight="bold")
    ax.text(6.2, 0.9, "拿到报告先对表：审的，和链上跑的，是不是同一套代码",
            ha="center", fontsize=10.5, color=SUB)

    save(fig, "audit-scope.png")


if __name__ == "__main__":
    fig_pipeline()
    fig_severity()
    fig_scope()
