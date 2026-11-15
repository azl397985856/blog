#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
生成《blob》(web3-blob.md) 的示意图（成本对账柱状图）。

风格约定与 tools/chan-kline-gen.py 保持一致：
- 配色 #e8554e / #1fa06b / #3d6a99 / #2e3a46，白底，去坐标轴框，dpi=150
输出：source/images/web3/blob-vs-calldata.png
运行：python3 tools/web3-blob-figs.py
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import os

plt.rcParams["font.sans-serif"] = ["PingFang SC", "Hiragino Sans GB"]
plt.rcParams["axes.unicode_minus"] = False

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                   "..", "source", "images", "web3")
UP_FACE, UP_EDGE = "#e8554e", "#c13a34"
DN_FACE, DN_EDGE = "#1fa06b", "#157a52"
INK, SUB, GUIDE = "#2e3a46", "#7b8794", "#8a93a0"
RED, GREEN = "#c13a34", "#1fa06b"


def save(fig, fname):
    fig.savefig(os.path.join(OUT, fname), dpi=150, facecolor="white",
                bbox_inches="tight")
    plt.close(fig)
    print("saved", fname)


def fig_blob_vs_calldata():
    fig, ax = plt.subplots(figsize=(9.8, 5.6))

    names = ["calldata\n（16 gas/字节，老路）",
             "calldata\n（EIP-7623 托底 40，Pectra 后）",
             "blob\n（EIP-4844，固定 131072 gas）"]
    vals = [251.66, 629.15, 15.73]
    colors = [RED, "#c13a34", GREEN]

    bars = ax.bar(range(3), vals, width=0.52, color=colors,
                  edgecolor=[c for c in colors], lw=1.2, zorder=3)
    for i, (b, v) in enumerate(zip(bars, vals)):
        ax.text(b.get_x() + b.get_width() / 2, v + 14, f"{v:,.2f} 美元",
                ha="center", fontsize=15, color=colors[i], fontweight="bold",
                zorder=4)

    # 倍数标注
    ax.annotate("40 倍", xy=(1, 629.15), xytext=(1.62, 480),
                fontsize=14, color=INK, fontweight="bold", ha="center",
                arrowprops=dict(arrowstyle="-|>", color=INK, lw=1.8))
    ax.annotate("16 倍", xy=(0, 251.66), xytext=(0.62, 300),
                fontsize=14, color=INK, fontweight="bold", ha="center",
                arrowprops=dict(arrowstyle="-|>", color=INK, lw=1.8))

    ax.set_xticks(range(3))
    ax.set_xticklabels(names, fontsize=12.5, color=INK)
    ax.set_ylabel("成本（美元）", fontsize=13, color=SUB)
    ax.set_ylim(0, 720)
    ax.set_yticks([])
    for sname, spine in ax.spines.items():
        spine.set_visible(sname == "bottom")
    ax.spines["bottom"].set_color(SUB)
    ax.grid(axis="y", color=GUIDE, lw=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(axis="x", length=0)

    ax.set_title("同一批 512 KiB 数据发回 L1 的成本对账（假设 ETH $3000、10 gwei）",
                 fontsize=15, color=INK, fontweight="bold", pad=16)
    ax.text(0.5, -0.24, "L2 省下来的这笔钱让利给用户，就是“一笔转账几分钱”的由来",
            transform=ax.transAxes, ha="center", fontsize=12, color=SUB)

    save(fig, "blob-vs-calldata.png")


if __name__ == "__main__":
    fig_blob_vs_calldata()
