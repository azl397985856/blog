#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
生成《DAO：没有老板的公司，以及它怎么被一秒钟搬空》(web3-dao.md) 的 3 张示意图。

风格约定与 tools/web3-mev-supply-chain-figs.py 保持一致：
- 配色 #e8554e / #1fa06b / #3d6a99 / #2e3a46，白底，去坐标轴框，dpi=150
输出：source/images/web3/dao-*.png
运行：python3 tools/web3-dao-figs.py
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Rectangle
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


def arrow(ax, x0, y0, x1, y1, color, lw=2.2, ms=18, ls="-"):
    ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1), arrowstyle="-|>",
                                 mutation_scale=ms, color=color, lw=lw,
                                 linestyle=ls, zorder=2, shrinkA=0, shrinkB=0))


def blank(ax, xlim=12.8, ylim=10):
    ax.set_xlim(0, xlim)
    ax.set_ylim(0, ylim)
    ax.set_xticks([])
    ax.set_yticks([])
    for s in ax.spines.values():
        s.set_visible(False)


# ---------------------------------------------------------------- fig 1
def fig_governance_flow():
    """正常治理流程时间线：T+0 提案 -> 44.5% 参与通过 -> T+217h 执行"""
    fig, ax = plt.subplots(figsize=(12.8, 5.8))
    blank(ax)

    ax.text(6.4, 9.4, "正常治理：一笔 50 万美元支出，从提案到划款要走 217 小时",
            ha="center", fontsize=17, color=INK, fontweight="bold")

    stages = [
        ("① 提案",     ["业主动议上链", "Alice 持 250 枚", "≥ 门槛 100 枚"], BLUE,  "T+0h"),
        ("② 投票期",   ["为期 7 天", "赞成 4,150", "反对 300"],              BLUE,  "T+1h 起"),
        ("③ quorum",   ["参与 44.5% ≥ 20%", "赞成率 93.3% 过半", "=> 通过"],  GREEN, "T+169h"),
        ("④ 公示期",   ["Timelock 锁 48h", "链上全程可见", "发现问题可撤销"], RED,   "T+169~217h"),
        ("⑤ 自动执行", ["合约自动划款", "转出 500,000", "USDC，无人签字"],   GREEN, "T+217h"),
    ]
    w, h, cy = 2.0, 2.7, 6.3
    xs = [1.35, 3.85, 6.35, 8.85, 11.35]
    for (title, lines, color, tlab), x in zip(stages, xs):
        ax.add_patch(FancyBboxPatch((x - w / 2, cy - h / 2), w, h,
                                    boxstyle="round,pad=0.14",
                                    facecolor="#ffffff", edgecolor=color,
                                    lw=2.6, zorder=3))
        ax.text(x, cy + h / 2 - 0.52, title, ha="center", va="center",
                fontsize=14, color=color, fontweight="bold", zorder=4)
        for i, line in enumerate(lines):
            ax.text(x, cy + h / 2 - 1.12 - i * 0.52, line, ha="center",
                    va="center", fontsize=9.8, color=INK, zorder=4)
        ax.text(x, cy - h / 2 - 0.42, tlab, ha="center", fontsize=10.5,
                color=SUB, fontweight="bold")
    for x0, x1 in zip(xs[:-1], xs[1:]):
        arrow(ax, x0 + w / 2 + 0.14, cy, x1 - w / 2 - 0.14, cy, INK, lw=2.4, ms=16)

    # 等比时间条：提案+投票 169h，公示期 48h，合计 217h
    bx0, bw_total, by, bh = 0.28, 12.14, 2.5, 0.75
    w1 = bw_total * 169 / 217
    w2 = bw_total * 48 / 217
    ax.add_patch(Rectangle((bx0, by), w1, bh, facecolor=BLUE, edgecolor="none",
                           alpha=0.25, zorder=2))
    ax.add_patch(Rectangle((bx0 + w1, by), w2, bh, facecolor=RED, edgecolor="none",
                           alpha=0.25, zorder=2))
    ax.text(bx0 + w1 / 2, by + bh / 2, "提案 + 投票期 169 小时", ha="center",
            va="center", fontsize=11.5, color=BLUE, fontweight="bold", zorder=4)
    ax.text(bx0 + w1 + w2 / 2, by + bh / 2, "公示期 48 小时", ha="center",
            va="center", fontsize=11.5, color=RED, fontweight="bold", zorder=4)
    for x, lab, ha in [(bx0, "T+0h 提案", "left"),
                       (bx0 + w1, "T+169h 通过", "center"),
                       (bx0 + bw_total, "T+217h 执行", "right")]:
        ax.text(x, by - 0.38, lab, ha=ha, fontsize=10.5, color=SUB,
                fontweight="bold")
    ax.annotate("这 48 小时是给全小区留的反悔窗口",
                xy=(bx0 + w1 + w2 / 2, by + bh + 0.05),
                xytext=(7.7, 4.15), fontsize=11.5, color=RED,
                fontweight="bold", ha="center",
                arrowprops=dict(arrowstyle="-|>", color=RED, lw=1.6))

    ax.text(6.4, 0.8, "慢是慢了点，但每一分钱的去向都在链上，谁也赖不了账",
            ha="center", fontsize=13, color=INK, fontweight="bold")

    save(fig, "dao-governance-flow.png")


# ---------------------------------------------------------------- fig 2
def fig_flashloan_attack():
    """闪电贷攻击对照：无 timelock 净赚 $181,695,800 vs 有 24h timelock 净亏 $304,200"""
    fig, ax = plt.subplots(figsize=(12.8, 6.8))
    blank(ax)

    ax.text(6.4, 9.5, "同一套攻击四步，唯一变量：有没有 24 小时公示期",
            ha="center", fontsize=17, color=INK, fontweight="bold")

    def panel(cx, title, color, rows, banner_title, banner_sub, banner_face):
        ax.text(cx, 8.7, title, ha="center", fontsize=14.5, color=color,
                fontweight="bold")
        ys = [7.7, 6.35, 5.0, 3.65]
        h, w = 0.95, 5.1
        for (t1, t2), y in zip(rows, ys):
            ax.add_patch(FancyBboxPatch((cx - w / 2, y - h / 2), w, h,
                                        boxstyle="round,pad=0.1",
                                        facecolor="#ffffff", edgecolor=color,
                                        lw=2.2, zorder=3))
            ax.text(cx, y + 0.22, t1, ha="center", fontsize=12, color=INK,
                    fontweight="bold", zorder=4)
            ax.text(cx, y - 0.28, t2, ha="center", fontsize=9.5, color=SUB,
                    zorder=4)
        for y0, y1 in zip(ys[:-1], ys[1:]):
            arrow(ax, cx, y0 - h / 2 - 0.12, cx, y1 + h / 2 + 0.12, color,
                  lw=2.2, ms=14)
        ax.add_patch(FancyBboxPatch((cx - w / 2, 1.15), w, 1.25,
                                    boxstyle="round,pad=0.1",
                                    facecolor=banner_face, edgecolor=color,
                                    lw=2.6, zorder=3))
        ax.text(cx, 2.0, banner_title, ha="center", fontsize=15.5,
                color=color, fontweight="bold", zorder=4)
        ax.text(cx, 1.45, banner_sub, ha="center", fontsize=9.5, color=INK,
                zorder=4)

    panel(3.2, "无 Timelock（Beanstalk 同款）", RED,
          [("① 闪电贷借入 60,000,000 票", "零抵押，一分钟前还是穷光蛋"),
           ("② 借来的票全部投赞成", "外加 25 万美元“慈善捐款”贿选"),
           ("③ 提案通过，当块执行", "没有公示期，通过即可动钱"),
           ("④ 归还闪电贷", "金库 $182,000,000 已被搬空")],
          "净利润 +$181,695,800", "13 秒走完全程：借票 → 投票 → 搬空 → 还钱",
          "#fdf1f0")

    panel(9.6, "有 24h Timelock（只加这一条）", GREEN,
          [("① 闪电贷借入 60,000,000 票", "同样顺利，一秒成为控股方"),
           ("② 借来的票全部投赞成", "投票结果一模一样：66.0% / 93.2%"),
           ("③ 提案通过，但卡在公示期", "24 小时内不可执行"),
           ("④ 社区发现，守护者撤销", "票早已归还，金库分文未动")],
          "净利润 −$304,200", "倒贴手续费 $54,000 + 贿款 $250,000 + gas $200",
          "#eaf6f1")

    ax.text(6.4, 0.35, "投票环节完全相同，结局天差地别——差的就是那 24 小时",
            ha="center", fontsize=12.5, color=INK, fontweight="bold")

    save(fig, "dao-flashloan-attack.png")


# ---------------------------------------------------------------- fig 3
def fig_timelock_shield():
    """Timelock 原理：借来的票保质期只有一个区块，公示期一过票已失效"""
    fig, ax = plt.subplots(figsize=(12.4, 5.4))
    blank(ax, xlim=12.4)

    ax.text(6.2, 9.4, "借来的票，保质期只有一个区块；公示期却要撑 24 小时",
            ha="center", fontsize=16.5, color=INK, fontweight="bold")

    # 上行：无 Timelock
    ax.text(0.35, 7.6, "无公示期", ha="left", fontsize=13.5, color=RED,
            fontweight="bold")
    ax.add_patch(Rectangle((2.9, 7.15), 0.55, 0.9, facecolor=RED,
                           edgecolor="none", zorder=3))
    ax.text(3.17, 8.45, "借票的区块", ha="center", fontsize=10.5, color=RED,
            fontweight="bold")
    ax.text(3.17, 6.8, "票在手上的全部时间", ha="center", fontsize=9.5, color=SUB)
    arrow(ax, 3.5, 7.6, 4.4, 7.6, RED, lw=2.6, ms=20)
    ax.add_patch(FancyBboxPatch((4.5, 7.0), 4.6, 1.2, boxstyle="round,pad=0.12",
                                facecolor="#fdf1f0", edgecolor=RED, lw=2.4,
                                zorder=3))
    ax.text(6.8, 7.85, "当块执行：金库 $182,000,000 搬空", ha="center",
            fontsize=13, color=RED, fontweight="bold", zorder=4)
    ax.text(6.8, 7.3, "执行就发生在借票的同一个区块里，票还没还", ha="center",
            fontsize=10, color=INK, zorder=4)
    ax.text(11.6, 7.6, "攻击得手", ha="center", fontsize=12.5, color=RED,
            fontweight="bold")

    # 下行：有 Timelock
    ax.text(0.35, 3.95, "有公示期", ha="left", fontsize=13.5, color=GREEN,
            fontweight="bold")
    ax.add_patch(Rectangle((2.9, 3.5), 0.55, 0.9, facecolor=RED,
                           edgecolor="none", zorder=3))
    ax.text(3.17, 4.8, "借票的区块", ha="center", fontsize=10.5, color=RED,
            fontweight="bold")
    ax.text(3.17, 3.15, "12 秒后票必须归还", ha="center", fontsize=9.5, color=SUB)
    arrow(ax, 3.5, 3.95, 4.4, 3.95, GREEN, lw=2.6, ms=20)
    ax.add_patch(Rectangle((4.5, 3.5), 4.6, 0.9, facecolor=GREEN,
                           edgecolor="none", alpha=0.22, zorder=2))
    ax.text(6.8, 3.95, "公示期 24 小时（示意图，非等比例）", ha="center",
            va="center", fontsize=11.5, color=GREEN, fontweight="bold", zorder=4)
    ax.text(6.8, 2.75, "任何人可审查，守护者 multisig 可撤销", ha="center",
            fontsize=10, color=SUB)
    arrow(ax, 9.15, 3.95, 9.7, 3.95, GREEN, lw=2.6, ms=20)
    ax.add_patch(FancyBboxPatch((9.8, 3.3), 2.4, 1.3, boxstyle="round,pad=0.12",
                                facecolor="#eaf6f1", edgecolor=GREEN, lw=2.4,
                                zorder=3))
    ax.text(11.0, 4.2, "执行时刻", ha="center", fontsize=12, color=GREEN,
            fontweight="bold", zorder=4)
    ax.text(11.0, 3.65, "手里已无一票", ha="center", fontsize=10, color=INK,
            zorder=4)

    ax.text(6.2, 1.3, "闪电贷的铁律：同一笔交易内必须还清——借来的票活不过一个区块，等不到执行那天",
            ha="center", fontsize=12.5, color=INK, fontweight="bold")

    save(fig, "dao-timelock-shield.png")


if __name__ == "__main__":
    fig_governance_flow()
    fig_flashloan_attack()
    fig_timelock_shield()
