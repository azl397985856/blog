#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
生成《PoS：不挖矿了，谁来出块？》(web3-pos.md) 的配图（6 张）。

风格约定与 tools/web3-rug-pull-figs.py 保持一致：
- 配色 #e8554e / #1fa06b / #3d6a99 / #2e3a46，白底，去坐标轴框，dpi=150
输出：source/images/web3/pos-timeline.png、pos-fork-choice.png、
      pos-vote.png、pos-two-thirds.png、pos-slashable.png、pos-inactivity-leak.png
运行：python3 tools/web3-pos-figs.py

数字出处：consensus-specs v1.6.0（主网现行规则）
- 不活跃泄漏：每个 epoch 不活跃分数 +4（泄漏期间），
  罚款 = 有效余额 × 分数 // (INACTIVITY_SCORE_BIAS(4) × INACTIVITY_PENALTY_QUOTIENT_BELLATRIX(2^24))
- 有效余额下调：余额 < 有效余额 - 0.25 ETH 时，每个 epoch 下调 1 ETH
"""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle, FancyArrowPatch

plt.rcParams["font.sans-serif"] = ["PingFang SC", "Hiragino Sans GB"]
plt.rcParams["axes.unicode_minus"] = False

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                   "..", "source", "images", "web3")
INK, SUB, GUIDE = "#2e3a46", "#7b8794", "#c9d1d9"
RED, GREEN, BLUE = "#e8554e", "#1fa06b", "#3d6a99"
RED_D, GREEN_D, BLUE_D = "#c13a34", "#157a52", "#2f5680"
GRAY = "#9aa5b1"
LIGHT = "#f3f5f7"

SLOTS_PER_EPOCH = 32
EPOCHS_PER_DAY = 24 * 3600 / (32 * 12)   # 225


def save(fig, fname):
    fig.savefig(os.path.join(OUT, fname), dpi=150, facecolor="white",
                bbox_inches="tight")
    plt.close(fig)
    print("saved", fname)


def canvas(w, h):
    """返回一张 w×h 英寸的空白画布，数据坐标 = 英寸"""
    fig = plt.figure(figsize=(w, h))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, w)
    ax.set_ylim(0, h)
    ax.set_xticks([])
    ax.set_yticks([])
    for s in ax.spines.values():
        s.set_visible(False)
    return fig, ax


def block(ax, cx, cy, color, s=0.62):
    ax.add_patch(Rectangle((cx - s / 2, cy - s / 2), s, s, facecolor="white",
                           edgecolor=color, lw=2.2, zorder=3))


# ---------------------------------------------------------------- 图 1 时间轴
def fig_timeline():
    fig, ax = canvas(11.6, 4.7)
    ax.text(5.8, 4.28, "PoS 的时间轴：slot、epoch、checkpoint", ha="center",
            va="center", fontsize=20, fontweight="bold", color=INK)

    x0, w, n = 1.75, 0.26, SLOTS_PER_EPOCH
    span = w * n                      # 8.32，右端 10.07
    yb, hb = 2.05, 0.8
    hot = 5                           # 高亮的 slot

    # 上方：投票带
    ax.add_patch(FancyBboxPatch((x0, 3.18), span, 0.5,
                                boxstyle="round,pad=0,rounding_size=0.08",
                                facecolor="#e6f4ee", edgecolor=GREEN, lw=1.2))
    ax.text(x0 + span / 2, 3.43, "每个 slot 12 秒：委员会对链头投票",
            ha="center", va="center", fontsize=12.5, color=GREEN_D)
    for i in range(n):
        xc = x0 + w * i + w / 2
        ax.add_patch(FancyArrowPatch((xc, 3.16), (xc, 2.89), arrowstyle="-|>",
                                     mutation_scale=7, color=GREEN, lw=0.9))

    # 中间：32 个 slot 格子
    for i in range(n):
        on = (i == hot)
        ax.add_patch(Rectangle((x0 + w * i, yb), w, hb,
                               facecolor=RED if on else LIGHT,
                               edgecolor=RED_D if on else GUIDE,
                               lw=1.5 if on else 1.0, zorder=3))
    ax.text(0.95, yb + hb / 2, "1 个\nepoch", ha="center", va="center",
            fontsize=13, color=INK, fontweight="bold")
    ax.text(x0 + w / 2, 1.86, "slot 0", ha="center", va="center", fontsize=10.5, color=SUB)
    ax.text(x0 + span - 0.06, 1.86, "slot 31", ha="right", va="center",
            fontsize=10.5, color=SUB)

    # 高亮 slot 的说明
    xc = x0 + w * (hot + 0.5)
    ax.add_patch(FancyArrowPatch((xc, 1.56), (xc, 2.02), arrowstyle="-|>",
                                 mutation_scale=10, color=RED_D, lw=1.3))
    ax.text(xc, 1.40, "slot 5 抽到验证者 #4821 出块", ha="center", va="center",
            fontsize=11.5, color=RED_D)

    # 右侧：checkpoint
    ax.plot([x0 + span, x0 + span], [1.75, 3.72], ls=(0, (4, 3)), color=BLUE_D, lw=1.3)
    ax.text(x0 + span + 0.15, 3.30, "epoch 结束", ha="left", va="center",
            fontsize=11.5, color=BLUE_D, fontweight="bold")
    ax.text(x0 + span + 0.15, 2.95, "checkpoint", ha="left", va="center",
            fontsize=11.5, color=BLUE_D, fontweight="bold")
    ax.text(x0 + span + 0.15, 2.60, "汇总这一轮的票", ha="left", va="center",
            fontsize=10.5, color=SUB)

    ax.text(5.8, 0.62, "1 个 epoch = 32 个 slot = 6.4 分钟；出块人每个 slot 抽一次，投票每个 epoch 结算一次",
            ha="center", va="center", fontsize=12, color=INK)
    save(fig, "pos-timeline.png")


# ---------------------------------------------------------------- 图 2 分叉数票
def fig_fork_choice():
    fig, ax = canvas(11.0, 6.0)
    ax.text(5.5, 5.6, "分叉了听谁的：按押金数票", ha="center", va="center",
            fontsize=20, fontweight="bold", color=INK)

    ym = 3.45
    r, f = (1.1, ym), (3.1, ym)
    up = [(5.1, 4.6), (7.1, 4.6), (9.1, 4.6)]
    lo = [(5.1, 2.3), (7.1, 2.3)]
    up_w, lo_w = ["票 6 ETH", "票 5 ETH", "票 4 ETH"], ["票 12 ETH", "票 6 ETH"]

    for a, b in ((r, f),):
        ax.plot([a[0], b[0]], [a[1], b[1]], color=INK, lw=2.2, zorder=2)
    for path, color in (([f] + up, GRAY), ([f] + lo, GREEN)):
        for a, b in zip(path, path[1:]):
            ax.plot([a[0], b[0]], [a[1], b[1]], color=color, lw=2.4, zorder=2)
    block(ax, *r, INK)
    block(ax, *f, INK)
    for p in up:
        block(ax, *p, GRAY)
    for p in lo:
        block(ax, *p, GREEN)

    ax.text(r[0], 2.95, "共同祖先", ha="center", va="center", fontsize=11, color=SUB)
    ax.text(f[0], 2.95, "slot 99 的块", ha="center", va="center", fontsize=11, color=SUB)
    ax.text(up[0][0], up[0][1] + 0.58, "Alice，slot 100", ha="center", va="center",
            fontsize=11, color=SUB)
    ax.text(lo[0][0], lo[0][1] + 0.64, "Bob，slot 101", ha="center", va="center",
            fontsize=11, color=GREEN_D)
    for (x, y), t in zip(up, up_w):
        ax.text(x, y - 0.58, t, ha="center", va="center", fontsize=11.5, color=SUB)
    for (x, y), t in zip(lo, lo_w):
        ax.text(x, y - 0.58, t, ha="center", va="center", fontsize=11.5, color=GREEN_D)

    ax.text(9.55, 4.6, "3 个块，票重合计 15 ETH", ha="left", va="center",
            fontsize=12, color=SUB)
    ax.add_patch(FancyBboxPatch((9.48, 1.98), 1.42, 0.64,
                                boxstyle="round,pad=0.04",
                                facecolor="#e6f4ee", edgecolor=GREEN, lw=1.6))
    ax.text(10.19, 2.30, "主链：18 ETH", ha="center", va="center",
            fontsize=12, color=GREEN_D, fontweight="bold")

    ax.text(5.5, 1.12, "每个验证者一票，按有效余额计重；从分叉点往树叶数，累计票重最大的分支是主链",
            ha="center", va="center", fontsize=12, color=INK)
    ax.text(5.5, 0.62, "块少的分支照样能赢。这套数票规则叫 LMD-GHOST",
            ha="center", va="center", fontsize=12, color=INK)
    save(fig, "pos-fork-choice.png")


# ---------------------------------------------------------------- 图 4 两个 2/3
def fig_two_thirds():
    fig, ax = canvas(11.0, 5.3)
    ax.text(5.5, 4.92, "为什么是 2/3：两个 2/3 必然重叠", ha="center", va="center",
            fontsize=20, fontweight="bold", color=INK)

    xl, W = 1.0, 8.0
    third = W / 3
    h = 0.64
    ya, yb = 3.52, 2.46

    ax.add_patch(Rectangle((xl, 2.25), W, 2.2, facecolor=LIGHT, edgecolor="none", zorder=0))
    ax.add_patch(Rectangle((xl + third, 2.25), third, 2.2, facecolor="#fde3e1",
                           edgecolor="none", zorder=1))
    ax.add_patch(Rectangle((xl, ya), third * 2, h, facecolor=BLUE, edgecolor="none", zorder=2))
    ax.add_patch(Rectangle((xl + third, yb), third * 2, h, facecolor=RED, edgecolor="none", zorder=2))
    ax.text(xl + third, ya + h / 2, "给 checkpoint A 投票的押金：2/3",
            ha="center", va="center", fontsize=12.5, color="white", zorder=3)
    ax.text(xl + third * 2, yb + h / 2, "给矛盾的 checkpoint B 投票的押金：2/3",
            ha="center", va="center", fontsize=12.5, color="white", zorder=3)
    for x in (xl + third, xl + third * 2):
        ax.plot([x, x], [2.25, 4.45], ls=(0, (4, 3)), color=RED_D, lw=1.3, zorder=1)

    for x, t in ((xl, "0"), (xl + third, "1/3"), (xl + third * 2, "2/3"), (xl + W, "1 = 全网押金")):
        ha = "center" if t != "1 = 全网押金" else "right"
        ax.text(x, 1.95, t, ha=ha, va="center", fontsize=11.5, color=SUB)

    ax.text(5.5, 1.48, "重叠部分至少 1/3：两边都签了名", ha="center", va="center",
            fontsize=13.5, color=RED_D, fontweight="bold")
    ax.text(5.5, 0.92, "这批验证者手里有两张互相矛盾的票，构成环绕投票，会被罚没",
            ha="center", va="center", fontsize=12, color=INK)
    save(fig, "pos-two-thirds.png")


# ---------------------------------------------------------------- 图 3 一张票
def fig_vote():
    fig, ax = canvas(10.0, 5.0)
    ax.text(5.0, 4.6, "一张票上有三样东西", ha="center", va="center",
            fontsize=20, fontweight="bold", color=INK)

    rows = [
        ("链头", "我看到的主链最后一个块，比如块 3210", "上一节：数票用", BLUE_D),
        ("终点 target", "这次认账到的 checkpoint，比如第 101 个", "本节：算确认和最终确定", RED_D),
        ("起点 source", "上一次被确认的 checkpoint，比如第 100 个", "下一节：罚没时用到", GREEN_D),
    ]
    x0, w = 0.6, 8.8
    ax.add_patch(FancyBboxPatch((x0, 0.85), w, 3.35, boxstyle="round,pad=0.05",
                                facecolor="white", edgecolor=GUIDE, lw=1.6))
    for i, (name, desc, use, color) in enumerate(rows):
        y = 3.45 - i * 0.78
        ax.text(x0 + 0.35, y, name, ha="left", va="center", fontsize=13.5,
                color=color, fontweight="bold")
        ax.text(x0 + 2.25, y, desc, ha="left", va="center", fontsize=12, color=INK)
        ax.text(x0 + w - 0.3, y, use, ha="right", va="center", fontsize=11, color=SUB)
    ax.text(x0 + 0.35, 1.12, "下面是签名：验证者 #4821。谁的票、押了多少，全从签名上算",
            ha="left", va="center", fontsize=11.5, color=SUB)
    save(fig, "pos-vote.png")


# ---------------------------------------------------------------- 图 4 三种行为
def _panel(ax, px, py, w, h, title, color):
    ax.add_patch(FancyBboxPatch((px, py), w, h, boxstyle="round,pad=0.05",
                                facecolor="white", edgecolor=color, lw=1.6))
    ax.text(px + 0.35, py + h - 0.42, title, ha="left", va="center",
            fontsize=14.5, color=color, fontweight="bold")


def _bracket(ax, x1, x2, y, label, ly, color):
    ax.plot([x1, x1, x2, x2], [y - 0.09, y, y, y - 0.09], color=color, lw=2)
    ax.text((x1 + x2) / 2, ly, label, ha="center", va="center", fontsize=11.5, color=color)


def fig_slashable():
    fig, ax = canvas(11.6, 7.6)
    ax.text(5.8, 7.26, "三种会被罚没的行为，比的都是同一个人签过的东西", ha="center", va="center",
            fontsize=20, fontweight="bold", color=INK)

    PW, PH = 5.3, 3.05
    panels = [(0.35, 3.95), (5.95, 3.95), (0.35, 0.45), (5.95, 0.45)]
    titles = ["① 双出块", "② 双投票", "③ 环绕投票", "对照：离线"]
    colors = [RED_D, RED_D, RED_D, GREEN_D]
    for (px, py), t, c in zip(panels, titles, colors):
        _panel(ax, px, py, PW, PH, t, c)

    # ① 双出块
    px, py = panels[0]
    ax.add_patch(FancyBboxPatch((px + 0.5, py + 0.82), 4.3, 1.22,
                                boxstyle="round,pad=0,rounding_size=0.08",
                                facecolor=LIGHT, edgecolor=GUIDE))
    ax.text(px + 2.65, py + 1.86, "slot 1000", ha="center", va="center",
            fontsize=11, color=SUB)
    for dx, name in ((1.3, "块 X"), (3.95, "块 Y")):
        ax.add_patch(Rectangle((px + dx - 0.4, py + 1.13), 0.8, 0.5,
                               facecolor="white", edgecolor=RED_D, lw=1.8))
        ax.text(px + dx, py + 1.38, name, ha="center", va="center", fontsize=12, color=INK)
    ax.text(px + 2.65, py + 1.38, "同一个\n签名", ha="center", va="center",
            fontsize=10.5, color=RED_D)
    ax.text(px + PW / 2, py + 0.42, "同一个人，在同一个 slot 签了两个不同的块", ha="center",
            va="center", fontsize=12, color=INK)

    # ② 双投票
    px, py = panels[1]
    cards = [(1.42, "票 1：目标 = 第 100 个 epoch，链头 = X"),
             (0.62, "票 2：目标 = 第 100 个 epoch，链头 = Y")]
    for cy, t in cards:
        ax.add_patch(FancyBboxPatch((px + 0.5, py + cy), 4.3, 0.62,
                                    boxstyle="round,pad=0,rounding_size=0.06",
                                    facecolor=LIGHT, edgecolor=GUIDE))
        ax.add_patch(Rectangle((px + 0.5, py + cy), 0.09, 0.62, facecolor=RED_D, edgecolor="none"))
        ax.text(px + 0.78, py + cy + 0.31, t, ha="left", va="center", fontsize=11.5, color=INK)
    ax.text(px + PW / 2, py + 0.42, "同一个人，在同一个 epoch 签了两张不同的票", ha="center",
            va="center", fontsize=12, color=INK)

    # ③ 环绕投票
    px, py = panels[2]
    y0 = py + 1.08
    ax.plot([px + 0.6, px + 4.85], [y0, y0], color=INK, lw=1.3)
    ax.text(px + 4.80, y0 + 0.24, "epoch 编号", ha="right", va="center", fontsize=10, color=SUB)

    def xe(e, px=px):
        return px + 0.85 + (e - 92) * 0.44
    for e in range(92, 101):
        ax.plot([xe(e), xe(e)], [y0 - 0.06, y0 + 0.06], color=INK, lw=1.1)
        ax.text(xe(e), y0 - 0.22, str(e), ha="center", va="center", fontsize=9.5, color=SUB)
    _bracket(ax, xe(92), xe(100), py + 2.02, "第 100 个 epoch 投的：起点 92，终点 100", py + 2.24, RED_D)
    _bracket(ax, xe(94), xe(98), py + 1.52, "第 98 个 epoch 投的：起点 94，终点 98", py + 1.72, BLUE_D)
    ax.text(px + PW / 2, py + 0.42, "同一个人先后投的两张票，后一张把前一张整段包住", ha="center",
            va="center", fontsize=12, color=INK)

    # 对照：离线
    px, py = panels[3]
    y0 = py + 1.08
    ax.plot([px + 0.6, px + 4.85], [y0, y0], color=INK, lw=1.3)
    ax.text(px + 4.80, y0 + 0.24, "epoch 编号", ha="right", va="center", fontsize=10, color=SUB)
    ax.add_patch(Rectangle((px + 0.85, y0 - 0.16), 3.52, 0.32, facecolor="#e6f4ee",
                           edgecolor=GREEN, hatch="///", lw=1.2))
    ax.text(px + 2.61, py + 1.72, "离线 100 个 epoch：一张票都没签", ha="center",
            va="center", fontsize=11.5, color=GREEN_D)
    ax.text(px + PW / 2, py + 0.42, "没有签名就没有证据，不算 slashing", ha="center",
            va="center", fontsize=12, color=INK)
    save(fig, "pos-slashable.png")


# ---------------------------------------------------------------- 图 6 不活跃泄漏
def leak_curve(days=28):
    """泄漏期间全程离线：返回 (天数, 亏掉的本金百分比, 余额扣到 16 ETH 的天数)"""
    GWEI = 10 ** 9
    bal, eb = 32 * GWEI, 32 * GWEI
    score, xs, ys, eject = 0, [0.0], [0.0], None
    for n in range(1, int(days * EPOCHS_PER_DAY) + 1):
        score += 4                                   # INACTIVITY_SCORE_BIAS
        bal -= eb * score // (4 * 2 ** 24)           # 不活跃罚款
        if bal < eb - GWEI // 4:                     # 每个 epoch 最多下调 1 ETH
            eb -= GWEI
        if eject is None and eb <= 16 * GWEI:
            eject = n / EPOCHS_PER_DAY
        xs.append(n / EPOCHS_PER_DAY)
        ys.append(100 * (1 - bal / (32 * GWEI)))
    return xs, ys, eject


def fig_inactivity_leak():
    xs, ys, eject = leak_curve()
    fig = plt.figure(figsize=(10.5, 6.2))
    ax = fig.add_axes([0.105, 0.115, 0.87, 0.755])

    ax.plot(xs, ys, color=RED, lw=2.8, zorder=3,
            label="全网 1/3 以上掉线，最终确定停摆：全程离线")
    ax.plot(xs, [0] * len(xs), color=GREEN, lw=2.4, zorder=3,
            label="全网正常，只有自己掉线")
    for d in (7, 14, 21):
        y = ys[int(d * EPOCHS_PER_DAY)]
        ax.plot([d], [y], "o", color=RED_D, ms=6, zorder=4)
        ax.annotate(f"{d} 天：约 {y:.0f}%", (d, y), xytext=(8, 8),
                    textcoords="offset points", fontsize=11.5, color=RED_D)
    if eject:
        ax.axvline(eject, color=BLUE_D, ls=(0, (4, 3)), lw=1.4, zorder=2)
        ax.text(eject + 0.4, 33, f"余额扣到 16 ETH，被清退出\n验证者队伍：约第 {eject:.0f} 天",
                ha="left", va="center", fontsize=11.5, color=BLUE_D)
        ax.text(eject + 0.4, 2.0, "罚款接近 0\n损失主要是没赚到的奖励",
                ha="left", va="bottom", fontsize=11.5, color=GREEN_D)

    ax.set_xlim(0, 28)
    ax.set_ylim(0, 80)
    ax.set_xlabel("离线天数", fontsize=12.5, color=INK)
    ax.set_ylabel("亏掉的本金（%）", fontsize=12.5, color=INK)
    ax.set_title("不活跃惩罚（inactivity leak）：罚款按离线时长的平方增长", fontsize=19,
                 color=INK, fontweight="bold", pad=14)
    ax.grid(axis="y", color="#e6e9ed", lw=0.9, zorder=0)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(GUIDE)
    ax.tick_params(colors=SUB, labelsize=11)
    ax.legend(loc="upper left", fontsize=11.5, frameon=False)
    save(fig, "pos-inactivity-leak.png")
    for d in (1, 3, 7, 10, 14, 18, 21, 28):
        print(f"  离线 {d:2d} 天 → 亏 {ys[int(d * EPOCHS_PER_DAY)]:.1f}%")
    print(f"  余额扣到 16 ETH：第 {eject:.1f} 天")


if __name__ == "__main__":
    fig_timeline()
    fig_fork_choice()
    fig_vote()
    fig_two_thirds()
    fig_slashable()
    fig_inactivity_leak()
