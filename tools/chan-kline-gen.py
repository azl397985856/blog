#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
生成《缠论》(zen-k-line.md) 的 8 张示意图，替换已失效的 p.ipic.vip 外链图。

风格约定与 tools/kline-gen.py 保持一致：
- 红色 = 阳线，绿色 = 阴线（缠论 K 线包含上下影线，包含关系按整根高低点比较）
输出：source/images/kline/chan-*.png
运行：python3 tools/chan-kline-gen.py
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Patch
import os

plt.rcParams["font.sans-serif"] = ["PingFang SC", "Hiragino Sans GB"]
plt.rcParams["axes.unicode_minus"] = False

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                   "..", "source", "images", "kline")

UP_FACE, UP_EDGE = "#e8554e", "#c13a34"
DN_FACE, DN_EDGE = "#1fa06b", "#157a52"
INK, SUB, GUIDE = "#2e3a46", "#7b8794", "#8a93a0"
BLUE, RED_SEG = "#3d6a99", "#c13a34"


def draw_candle(ax, i, o, h, l, c, face=None, edge=None, alpha=1.0, lw=1.4):
    face = face or (UP_FACE if c >= o else DN_FACE)
    edge = edge or (UP_EDGE if c >= o else DN_EDGE)
    ax.plot([i, i], [l, h], color=edge, lw=lw, zorder=3, alpha=alpha,
            solid_capstyle="round")
    top, bot = max(o, c), min(o, c)
    hgt = max(top - bot, 0.15)
    ax.add_patch(Rectangle((i - 0.3, bot), 0.6, hgt, facecolor=face,
                           edgecolor=edge, lw=1.1, alpha=alpha, zorder=3.1))


def clean(ax):
    ax.set_xticks([])
    ax.set_yticks([])
    for s in ax.spines.values():
        s.set_visible(False)
    ax.grid(axis="y", color="#eef1f5", lw=0.8)
    ax.set_axisbelow(True)


def save(fig, fname):
    fig.savefig(os.path.join(OUT, fname), dpi=150, facecolor="white",
                bbox_inches="tight")
    plt.close(fig)
    print("saved", fname)


def new_fig(npanel, height=4.2):
    fig, axes = plt.subplots(1, npanel, figsize=(4.4 * npanel, height))
    if npanel == 1:
        axes = [axes]
    return fig, axes


# ---------------------------------------------------------------- 1. 包含关系
def fig_inclusion():
    fig, axes = new_fig(2)
    cases = [
        ("前面完全包含后面",
         [(42, 60, 40, 57), (47, 55, 45, 53)],
         [("前一根", 0, 50), ("后一根", 1, 49)],
         "前一根的高点更高、低点更低，\n整根把后一根“罩住”"),
        ("后面完全包含前面",
         [(47, 55, 45, 53), (42, 60, 40, 57)],
         [("前一根", 0, 49), ("后一根", 1, 50)],
         "后一根的高点更高、低点更低，\n整根把前一根“罩住”"),
    ]
    for ax, (name, candles, labels, note) in zip(axes, cases):
        for i, (o, h, l, c) in enumerate(candles):
            draw_candle(ax, i, o, h, l, c)
        hmax = max(c[1] for c in candles)
        lmin = min(c[2] for c in candles)
        container = 0 if candles[0][1] > candles[1][1] else 1
        ax.axhline(candles[container][1], color=GUIDE, lw=1,
                   linestyle=(0, (5, 4)), xmin=0.08, xmax=0.92)
        ax.axhline(candles[container][2], color=GUIDE, lw=1,
                   linestyle=(0, (5, 4)), xmin=0.08, xmax=0.92)
        for txt, x, y in labels:
            ax.text(x, y - 3.2, txt, ha="center", fontsize=10.5, color=INK)
        ax.set_xlim(-1, 2)
        ax.set_ylim(lmin - 5, hmax + 4)
        ax.set_title(name, fontsize=13, fontweight="bold", color=INK, pad=12)
        ax.text(0.5, lmin - 3.6, note, ha="center", fontsize=9.5, color=SUB)
        clean(ax)
    save(fig, "chan-01-inclusion.png")


# ---------------------------------------------------------------- 2. 不包含关系四种
def fig_no_inclusion():
    fig, axes = new_fig(4, height=4.0)
    panels = [
        ("上升 K 线", [(42, 48, 40, 46), (47, 53, 45, 51)],
         [("高点更高", 1, 53.6), ("低点更高", 1, 43.2)]),
        ("下降 K 线", [(58, 60, 52, 54), (53, 55, 47, 49)],
         [("高点更低", 1, 55.8), ("低点更低", 1, 45.2)]),
        ("顶分型", [(40, 46, 38, 44), (48, 58, 46, 56), (42, 50, 36, 42)],
         [("中间高点最高", 1, 58.8), ("低点也最高", 1, 44.6)]),
        ("底分型", [(56, 62, 54, 60), (48, 50, 42, 44), (54, 60, 46, 58)],
         [("中间低点最低", 1, 40.4), ("高点也最低", 1, 51.8)]),
    ]
    for ax, (name, candles, notes) in zip(axes, panels):
        for i, (o, h, l, c) in enumerate(candles):
            draw_candle(ax, i, o, h, l, c)
        if "顶分型" in name:
            ax.plot([-0.3, 1, 2.3], [46, 58, 50], color=GUIDE, lw=1.2,
                    linestyle=(0, (4, 3)), zorder=2)
        if "底分型" in name:
            ax.plot([-0.3, 1, 2.3], [54, 42, 46], color=GUIDE, lw=1.2,
                    linestyle=(0, (4, 3)), zorder=2)
        for txt, x, y in notes:
            ax.text(x, y, txt, ha="center", fontsize=9, color=SUB)
        n = len(candles)
        hmax = max(c[1] for c in candles)
        lmin = min(c[2] for c in candles)
        ax.set_xlim(-0.8, n - 0.2)
        ax.set_ylim(lmin - 2.5, hmax + 3.2)
        ax.set_title(name, fontsize=12.5, fontweight="bold", color=INK, pad=10)
        clean(ax)
    fig.suptitle("不包含关系的四种情况（相邻 K 线高低点完全错开）",
                 fontsize=13.5, fontweight="bold", color=INK, y=1.06)
    save(fig, "chan-02-no-inclusion.png")


# ---------------------------------------------------------------- 3/4. 包含关系处理
def fig_merge(direction="up"):
    fig, axes = new_fig(2)
    if direction == "up":
        title = "向上处理（高高原则）"
        note = "前两根是上升趋势 → 高高：高点取高的，低点也取高的"
        candles = [(41, 47, 40, 45), (46, 52, 45, 50),
                   (52, 60, 48, 58), (53, 56, 50, 55)]
        merged = (54, 60, 50, 57)   # 高点 max(60,56)=60，低点 max(48,50)=50
        label_hi, label_lo = "高点取高：60", "低点取高：50"
        face, edge = UP_FACE, UP_EDGE
    else:
        title = "向下处理（低低原则）"
        note = "前两根是下降趋势 → 低低：低点取低的，高点也取低的"
        candles = [(59, 62, 54, 56), (56, 59, 50, 52),
                   (50, 52, 40, 42), (46, 49, 44, 45)]
        merged = (44, 49, 40, 41)   # 低点 min(40,44)=40，高点 min(52,49)=49
        label_hi, label_lo = "高点取低：49", "低点取低：40"
        face, edge = DN_FACE, DN_EDGE

    # 处理前
    ax = axes[0]
    for i, (o, h, l, c) in enumerate(candles):
        gray = i < 2
        fc = "#dadee6" if gray else None
        ec = "#a9b2bd" if gray else None
        draw_candle(ax, i, o, h, l, c, face=fc, edge=ec)
    ax.annotate("", xy=(1.15, candles[1][3] + 1), xytext=(-0.4, candles[0][3]),
                arrowprops=dict(arrowstyle="-|>", color="#9aa4af", lw=1.6)) \
        if direction == "up" else \
        ax.annotate("", xy=(1.15, candles[1][3] - 1), xytext=(-0.4, candles[0][3]),
                    arrowprops=dict(arrowstyle="-|>", color="#9aa4af", lw=1.6))
    ax.add_patch(Rectangle((2.45, min(c[2] for c in candles[2:]) - 0.4),
                           1.1, max(c[1] for c in candles[2:]) - min(c[2] for c in candles[2:]) + 0.8,
                           facecolor="#fdf3d8", alpha=0.6, zorder=0.5))
    ax.text(1.5, max(c[1] for c in candles) + 0.8, "前两根定方向",
            fontsize=9.5, color=SUB)
    ax.text(3, min(c[2] for c in candles[2:]) - 2.2, "包含 → 待合并",
            fontsize=9.5, color=SUB, ha="center")
    ax.set_xlim(-1, 4.6)
    allv = [v for o, h, l, c in candles for v in (o, h, l, c)]
    ax.set_ylim(min(allv) - 5, max(allv) + 3.5)
    ax.set_title("处理前", fontsize=12.5, fontweight="bold", color=INK, pad=10)
    clean(ax)

    # 处理后
    ax = axes[1]
    for i, (o, h, l, c) in enumerate(candles[:2]):
        draw_candle(ax, i, o, h, l, c, face="#dadee6", edge="#a9b2bd")
    o, h, l, c = merged
    draw_candle(ax, 2.5, o, h, l, c, face=face, edge=edge, lw=1.8)
    ax.axhline(h, color=GUIDE, lw=1, linestyle=(0, (5, 4)), xmin=0.06, xmax=0.94)
    ax.axhline(l, color=GUIDE, lw=1, linestyle=(0, (5, 4)), xmin=0.06, xmax=0.94)
    ax.text(3.4, h, label_hi, fontsize=10, color=INK, va="center")
    ax.text(3.4, l, label_lo, fontsize=10, color=INK, va="center")
    ax.set_xlim(-1, 5.6)
    allv = [v for o, h, l, c in candles for v in (o, h, l, c)]
    ax.set_ylim(min(allv) - 5, max(allv) + 3.5)
    ax.set_title("处理后", fontsize=12.5, fontweight="bold", color=INK, pad=10)
    clean(ax)

    fig.suptitle(title, fontsize=13.5, fontweight="bold", color=INK, y=1.04)
    fig.text(0.5, -0.02, note, ha="center", fontsize=10, color=SUB)
    save(fig, f"chan-{'03' if direction == 'up' else '04'}-merge-{direction}.png")


# ---------------------------------------------------------------- 5. 笔与线段
def fig_stroke_segment():
    fig, axes = new_fig(2)

    # 笔：底分型 -> 独立K线 -> 顶分型
    ax = axes[0]
    up_stroke = [
        (30, 32, 22, 24),   # 底分型左
        (22, 24, 14, 15),   # 底分型中（最低）
        (28, 30, 20, 21),   # 底分型右
        (33, 41, 32, 40),   # 独立K线
        (41, 51, 40, 50),   # 顶分型中（最高）
        (44, 46, 38, 39),   # 顶分型右
    ]
    for i, (o, h, l, c) in enumerate(up_stroke):
        draw_candle(ax, i, o, h, l, c)
    ax.plot([1, 4], [14, 51], color="#e07b39", lw=2.6, zorder=4)
    ax.text(1.2, 11.5, "底分型", fontsize=10.5, color=INK, ha="center")
    ax.text(4, 53.6, "顶分型", fontsize=10.5, color=INK, ha="center")
    ax.text(2.5, 30, "独立 K 线", fontsize=9.5, color=SUB, rotation=68)
    ax.text(2.5, 58, "一笔 = 底分型 + 独立K线 + 顶分型",
            fontsize=11.5, color="#e07b39", ha="center", fontweight="bold")
    ax.set_xlim(-0.8, 5.8)
    ax.set_ylim(8, 63)
    ax.set_title("笔", fontsize=13, fontweight="bold", color=INK, pad=10)
    clean(ax)

    # 线段：三笔
    ax = axes[1]
    seg = [
        (25, 27, 17, 18),
        (33, 42, 32, 41),
        (44, 50, 43, 46),
        (40, 42, 30, 31),
        (30, 34, 26, 33),
        (38, 49, 37, 48),
        (50, 62, 49, 61),
        (54, 57, 50, 51),
    ]
    for i, (o, h, l, c) in enumerate(seg):
        draw_candle(ax, i, o, h, l, c, face="#dadee6", edge="#a9b2bd")
    # 三笔的折线（笔）
    zigzag_x = [1, 3, 5, 7]
    zigzag_y = [17, 46, 26, 62]
    ax.plot(zigzag_x, zigzag_y, color="#e07b39", lw=2.2, zorder=4)
    # 线段：起点到终点直线
    ax.plot([1, 7], [17, 62], color=INK, lw=3.2, zorder=5, alpha=0.75)
    for x, y, t, dy in zip(zigzag_x, zigzag_y, ["底", "顶", "底", "顶"], [-3.5, 3, -3.5, 3]):
        ax.text(x, y + dy, t, fontsize=10, color=INK, ha="center")
    ax.text(0.15, 67, "线段 = 至少 3 笔，画法：连接第一笔起点与最后一笔终点",
            fontsize=11, color=INK, fontweight="bold")
    ax.text(4, 38, "笔", fontsize=11, color="#e07b39")
    ax.text(6.1, 42, "线段", fontsize=11, color=INK, rotation=62)
    ax.set_xlim(-0.8, 7.8)
    ax.set_ylim(10, 72)
    ax.set_title("线段", fontsize=13, fontweight="bold", color=INK, pad=10)
    clean(ax)
    save(fig, "chan-05-stroke-segment.png")


# ---------------------------------------------------------------- 6. 走势中枢
def fig_zhongshu():
    fig, ax = plt.subplots(figsize=(9.5, 4.6))
    # 蓝色线段（进入段，上涨）
    ax.plot([0.5, 2.2, 3.2, 4.2], [18, 42, 30, 55], color=BLUE, lw=2.8,
            zorder=4, label="蓝色线段（上涨进入）")
    # 红色线段（中枢内震荡后离开）
    ax.plot([4.2, 5.0, 5.8, 6.6, 7.4, 8.4], [55, 40, 52, 36, 50, 68],
            color=RED_SEG, lw=2.8, zorder=4, label="红色线段")
    # 中枢黑框：红色线段中三段次级别走势的重叠区间
    ax.add_patch(Rectangle((4.2, 36), 3.2, 16, fill=False, edgecolor="#111111",
                           lw=2.2, linestyle=(0, (6, 3)), zorder=5))
    ax.text(5.8, 70, "黑色的框 = 走势中枢\n（至少三个连续次级别走势的重叠区间）",
            fontsize=11, color=INK, ha="center", fontweight="bold")
    ax.text(2.0, 12, "蓝色和红色的就是线段", fontsize=11, color=INK)
    ax.legend(loc="lower right", fontsize=10, frameon=False)
    ax.set_xlim(0, 9.2)
    ax.set_ylim(8, 80)
    ax.set_title("走势中枢", fontsize=14, fontweight="bold", color=INK, pad=12)
    clean(ax)
    save(fig, "chan-06-zhongshu.png")


# ---------------------------------------------------------------- 7/8. 背驰
def _macd_fig(bars, shade_spans, annotations, fname, title, price_ys):
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(9.5, 6.2),
                                   gridspec_kw={"height_ratios": [1, 1.15],
                                                "hspace": 0.14})
    # 价格走势（示意）
    xs = list(range(len(price_ys)))
    ax1.plot(xs, price_ys, color=INK, lw=2.2, marker="o", ms=4,
             mfc="white", mec=INK, zorder=4)
    ax1.set_xlim(-0.5, len(price_ys) - 0.5)
    ymin, ymax = min(price_ys), max(price_ys)
    ax1.set_ylim(ymin - (ymax - ymin) * 0.12, ymax + (ymax - ymin) * 0.10)
    clean(ax1)
    ax1.set_title(title, fontsize=13.5, fontweight="bold", color=INK, loc="left",
                  pad=8)

    # MACD 柱
    for i, v in enumerate(bars):
        color = UP_EDGE if v >= 0 else DN_EDGE
        ax2.bar(i, v, width=0.62, color=color, alpha=0.85, zorder=3)
    ax2.axhline(0, color=INK, lw=1.1, zorder=2)
    for (x0, x1, y0, y1, txt) in shade_spans:
        ax2.plot([x0, (x0 + x1) / 2, x1], [y0, (y1), y0], color="#e0a63d",
                 lw=1.6, linestyle=(0, (4, 3)), zorder=4)
        ax2.text((x0 + x1) / 2, y1 + 0.55, txt, fontsize=10.5, color="#b0731a",
                 ha="center", fontweight="bold")
    for (x, txt, dy, ha) in annotations:
        ax2.text(x, dy, txt, fontsize=10, color=SUB, ha=ha)
    ax2.set_xlim(-0.5, len(bars) - 0.5)
    pad = max(abs(min(bars)), abs(max(bars))) * 0.22
    ax2.set_ylim(min(bars) - pad, max(bars) + pad * 1.6)
    clean(ax2)
    ax2.text(0.005, 0.92, "MACD 柱", transform=ax2.transAxes, fontsize=10.5,
             color=SUB)
    save(fig, fname)


def fig_beichi():
    # 第一个三角形面积大，第二个三角形面积小
    bars = [1.2, 2.2, 3.2, 4.0, 3.0, 1.8, -0.8, -1.2, 0.9, 1.6, 1.9, 1.0, 0.4]
    shade = [(0, 5.9, 0, 4.0, "三角形①：面积大 → 动力足"),
             (8.1, 12, 0, 1.9, "三角形②：面积小 → 动力衰竭")]
    notes = [(6.6, "回落", 2.9, "center")]
    price_ys = [30, 36, 44, 52, 50, 46, 43, 47, 54, 58, 59, 57]
    _macd_fig(bars, shade, notes, "chan-07-beichi.png",
              "背驰：价格创新高，但 MACD 三角形面积变小（第一买卖点出现的地方）",
              price_ys)


def fig_beichi_gap():
    # 两个三角形中间隔一个零轴下方的三角形
    bars = [1.2, 2.4, 3.4, 4.2, 3.2, 2.0, -0.9, -1.8, -2.6, -1.9, -1.0,
            1.1, 1.8, 2.0, 1.2, 0.5]
    shade = [(0, 5.9, 0, 4.2, "三角形①：面积大"),
             (6.1, 10, -0.4, -2.6, "零轴下方的三角形"),
             (11.1, 15, 0, 2.0, "三角形②：面积小")]
    notes = [(5.9, "高点", 5.1, "center"), (10.9, "低点", -4.6, "center")]
    price_ys = [28, 35, 44, 52, 49, 45, 41, 36, 32, 36, 42, 50, 57, 60, 58]
    _macd_fig(bars, shade, notes, "chan-08-beichi-gap.png",
              "背驰：两个三角形也可以隔一个零轴下方的三角形", price_ys)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    fig_inclusion()
    fig_no_inclusion()
    fig_merge("up")
    fig_merge("down")
    fig_stroke_segment()
    fig_zhongshu()
    fig_beichi()
    fig_beichi_gap()
    print("done ->", OUT)
