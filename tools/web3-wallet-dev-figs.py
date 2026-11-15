#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
生成《钱包开发（续）：助记词、HD 派生与地址的来龙去脉》(web3-wallet-dev.md) 的 3 张示意图。

风格约定与 tools/chan-kline-gen.py 保持一致：
- matplotlib + Agg，PingFang SC，dpi=150，白底简洁
- 配色：#e8554e / #1fa06b / #3d6a99 / #2e3a46
输出：source/images/web3/wallet-*.png
运行：python3 tools/web3-wallet-dev-figs.py
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
import os

plt.rcParams["font.sans-serif"] = ["PingFang SC", "Hiragino Sans GB"]
plt.rcParams["axes.unicode_minus"] = False

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                   "..", "source", "images", "web3")

RED, GREEN, BLUE, INK = "#e8554e", "#1fa06b", "#3d6a99", "#2e3a46"
SUB, GUIDE = "#7b8794", "#8a93a0"


def save(fig, fname):
    fig.savefig(os.path.join(OUT, fname), dpi=150, facecolor="white",
                bbox_inches="tight")
    plt.close(fig)
    print("saved", fname)


def new_ax(w, h):
    fig, ax = plt.subplots(figsize=(w, h))
    fig.subplots_adjust(left=0, right=1, top=1, bottom=0)
    ax.set_xlim(0, w)
    ax.set_ylim(0, h)
    ax.set_xticks([])
    ax.set_yticks([])
    for s in ax.spines.values():
        s.set_visible(False)
    return fig, ax


def box(ax, cx, cy, w, h, fc="white", ec=INK, lw=1.4, alpha=1.0, ls="-"):
    p = FancyBboxPatch((cx - w / 2, cy - h / 2), w, h,
                       boxstyle="round,pad=0.05,rounding_size=0.10",
                       fc=fc, ec=ec, lw=lw, alpha=alpha, ls=ls, zorder=2)
    ax.add_patch(p)


def arrow(ax, x1, y1, x2, y2, color=INK, lw=1.6, alpha=1.0, ls="-"):
    a = FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>",
                        mutation_scale=15, color=color, lw=lw,
                        alpha=alpha, ls=ls, zorder=1,
                        shrinkA=0, shrinkB=0)
    ax.add_patch(a)


# ---------------------------------------------------------------- 管线图
def fig_pipeline():
    fig, ax = new_ax(14.6, 5.2)

    ax.text(7.3, 4.9, "从熵到地址：一条流水线", ha="center", va="center",
            fontsize=17, fontweight="bold", color=INK)
    ax.text(7.3, 4.5, "三份规范接力：BIP39 翻译成人话，BIP32/BIP44 生儿育女，Keccak 压缩成账号",
            ha="center", va="center", fontsize=10.5, color=SUB)

    xs = [1.15, 3.6, 6.05, 8.5, 10.95, 13.4]
    titles = ["熵", "助记词", "种子", "私钥", "公钥", "地址"]
    subs = [
        "掷 128 次硬币\n128 位随机数",
        "12 个人话单词\n自带防抄错自检位",
        "512 bit\n所有钥匙的祖先",
        "256 位大数\n从树上摘下来的",
        "曲线上的一个点\n可以随意公开",
        "0x + 40 位 hex\n能晒出来的账号",
    ]
    BW, BH, CY = 1.95, 1.5, 3.35
    for x, t, s_ in zip(xs, titles, subs):
        box(ax, x, CY, BW, BH, fc="white", ec=INK, lw=1.6)
        ax.text(x, CY + 0.42, t, ha="center", va="center",
                fontsize=15, fontweight="bold", color=INK)
        ax.text(x, CY - 0.32, s_, ha="center", va="center",
                fontsize=9.3, color=SUB, linespacing=1.5)

    # 箭头与"干了什么"标注
    labels = [
        "加校验和\n查 2048 词密码本",
        "PBKDF2\n慢磨 2048 轮",
        "HMAC-SHA512\n逐级 HD 派生",
        "secp256k1\n椭圆曲线乘法",
        "Keccak-256\n取后 20 字节",
    ]
    for i, lab in enumerate(labels):
        x1, x2 = xs[i] + BW / 2 + 0.14, xs[i + 1] - BW / 2 - 0.14
        arrow(ax, x1, CY, x2, CY, color=INK, lw=1.5)
        mx = (x1 + x2) / 2
        ax.text(mx, 2.22, lab, ha="center", va="center", fontsize=9.3,
                color=RED, linespacing=1.5)

    # 底部三个阶段条
    bars = [
        (0.25, 7.27, BLUE, 0.10, "BIP39：把随机数翻译成人话"),
        (7.27, 9.72, GREEN, 0.12, "BIP32/BIP44：种子长成密钥树"),
        (9.72, 14.35, RED, 0.08, "以太坊：公钥压缩成地址"),
    ]
    for x1, x2, c, a, t in bars:
        ax.add_patch(FancyBboxPatch((x1, 0.62), x2 - x1, 0.5,
                                    boxstyle="round,pad=0.02,rounding_size=0.10",
                                    fc=c, ec="none", alpha=a, zorder=0))
        ax.text((x1 + x2) / 2, 0.87, t, ha="center", va="center",
                fontsize=10, color=c, fontweight="bold")

    save(fig, "wallet-pipeline.png")


# ---------------------------------------------------------------- HD 树
def fig_hd_tree():
    fig, ax = new_ax(13.2, 8.4)

    ax.text(6.6, 8.05, "HD 派生树：一颗种子繁衍出一族钥匙", ha="center",
            va="center", fontsize=17, fontweight="bold", color=INK)

    # 节点：(cx, cy, w, h, 主文字, 小字, 边色)
    seed = (4.1, 7.15, 2.4, 0.62, "种子（512 bit）", None, BLUE)
    m = (4.1, 6.0, 2.7, 0.78, "m / 44' / 60'", "始祖", INK)
    acc0 = (2.5, 4.62, 1.9, 0.7, "账户 0'", None, INK)
    acc1 = (5.9, 4.62, 1.9, 0.7, "账户 1'", None, INK)
    ch0 = (1.5, 3.22, 1.7, 0.62, "外部链 0", None, INK)
    ch1 = (3.5, 3.22, 1.7, 0.62, "找零链 1", None, INK)
    addr_y, AW, AH = 1.85, 1.05, 0.58
    addrs = [(0.7, "地址 0"), (1.95, "地址 1"), (3.2, "地址 2")]

    for cx, cy, w, h, t, small, ec in [seed, m, acc0, acc1, ch0, ch1]:
        box(ax, cx, cy, w, h, fc="white", ec=ec, lw=1.5)
        if small:
            ax.text(cx, cy + 0.14, t, ha="center", va="center",
                    fontsize=12.5, fontweight="bold", color=INK)
            ax.text(cx, cy - 0.17, small, ha="center", va="center",
                    fontsize=9, color=SUB)
        else:
            ax.text(cx, cy, t, ha="center", va="center",
                    fontsize=12.5, fontweight="bold", color=INK)

    arrow(ax, 4.1, 7.15 - 0.31, 4.1, 6.0 + 0.39, color=INK)
    arrow(ax, 3.45, 5.8, 2.7, 4.97, color=INK)
    arrow(ax, 4.75, 5.8, 5.7, 4.97, color=INK)
    arrow(ax, 2.1, 4.4, 1.6, 3.53, color=INK)
    arrow(ax, 2.9, 4.4, 3.4, 3.53, color=INK)
    for axx, t in addrs:
        arrow(ax, 1.5, 3.22 - 0.31, axx, addr_y + AH / 2, color=INK, lw=1.2)
        box(ax, axx, addr_y, AW, AH, fc="white", ec=INK, lw=1.3)
        ax.text(axx, addr_y, t, ha="center", va="center",
                fontsize=11, fontweight="bold", color=INK)
    ax.text(3.3, addr_y, "…", ha="center", va="center",
            fontsize=15, color=SUB, fontweight="bold")

    # 账户 1' 的子树（虚线示意，同理）
    box(ax, 6.4, 3.22, 2.6, 0.62, fc="white", ec=GUIDE, lw=1.1, ls="--", alpha=0.75)
    ax.text(6.4, 3.22, "外部链 0 / 找零链 1（同理）", ha="center", va="center",
            fontsize=9, color=GUIDE)
    arrow(ax, 6.2, 4.27, 6.4, 3.53, color=GUIDE, lw=1.1, ls="--", alpha=0.75)

    # 右侧路径注释（与各层对齐）
    notes = [
        (7.15, "m：种子一步生成的主密钥", BLUE),
        (6.0, "44'：声明\"我遵循 BIP44\"\n60'：币种编号，以太坊的\"区号\"", RED),
        (4.62, "账户 0' / 1'：第几个账户\n带撇号 = hardened，各家锁各家的门", GREEN),
        (3.22, "外部链 0：放收钱的地址\n找零链 1：放找零的地址", SUB),
        (1.85, "地址 0,1,2…：第几个收款地址\n不带撇号 = 普通派生，只读钱包也能看", SUB),
    ]
    for y, t, c in notes:
        ax.plot([7.75, 7.95], [y, y], color=c, lw=1.6)
        ax.text(8.1, y, t, ha="left", va="center", fontsize=10.5,
                color=INK if c != SUB else SUB, linespacing=1.6)

    ax.text(6.6, 0.5, "m/44'/60'/0'/0/0，就是从树顶走到\"地址 0\"的那条路：路径唯一，结果唯一",
            ha="center", va="center", fontsize=11.5, color=RED)

    save(fig, "wallet-hd-tree.png")


# ---------------------------------------------------------------- 多链
def fig_multichain():
    fig, ax = new_ax(13, 7)

    ax.text(6.5, 6.62, "同一套助记词，为什么能管多条链？", ha="center",
            va="center", fontsize=17, fontweight="bold", color=INK)

    box(ax, 6.5, 5.85, 3.6, 0.66, fc="white", ec=BLUE, lw=1.6)
    ax.text(6.5, 5.85, "同一套助记词（12 个单词）", ha="center", va="center",
            fontsize=12.5, fontweight="bold", color=INK)

    arrow(ax, 6.5, 5.52, 6.5, 4.98, color=INK)
    ax.text(7.75, 5.25, "PBKDF2 · 2048 轮", ha="left", va="center",
            fontsize=9.3, color=RED)

    box(ax, 6.5, 4.62, 3.8, 0.72, fc="white", ec=BLUE, lw=1.6)
    ax.text(6.5, 4.75, "BIP39 种子（512 bit）", ha="center", va="center",
            fontsize=12.5, fontweight="bold", color=INK)
    ax.text(6.5, 4.45, "这一步与链无关，纯翻译", ha="center", va="center",
            fontsize=9, color=SUB)

    # 左：ETH；右：SOL
    arrow(ax, 5.55, 4.26, 3.6, 3.56, color=GREEN)
    arrow(ax, 7.45, 4.26, 9.4, 3.56, color=RED)
    ax.text(4.0, 4.0, "HD 派生", ha="center", va="center", fontsize=9.3, color=GREEN)
    ax.text(9.0, 4.0, "HD 派生", ha="center", va="center", fontsize=9.3, color=RED)

    box(ax, 3.3, 3.2, 3.1, 0.78, fc="white", ec=GREEN, lw=1.6)
    ax.text(3.3, 3.34, "m / 44' / 60'", ha="center", va="center",
            fontsize=13, fontweight="bold", color=INK)
    ax.text(3.3, 3.02, "60 = 以太坊的\"区号\"", ha="center", va="center",
            fontsize=9.3, color=SUB)

    box(ax, 9.7, 3.2, 3.1, 0.78, fc="white", ec=RED, lw=1.6)
    ax.text(9.7, 3.34, "m / 44' / 501'", ha="center", va="center",
            fontsize=13, fontweight="bold", color=INK)
    ax.text(9.7, 3.02, "501 = Solana 的\"区号\"", ha="center", va="center",
            fontsize=9.3, color=SUB)

    arrow(ax, 3.3, 2.79, 3.3, 2.28, color=GREEN)
    arrow(ax, 9.7, 2.79, 9.7, 2.28, color=RED)
    ax.text(4.62, 2.53, "secp256k1", ha="left", va="center",
            fontsize=9.3, color=GREEN)
    ax.text(8.38, 2.53, "ed25519", ha="right", va="center",
            fontsize=9.3, color=RED)

    box(ax, 3.3, 1.92, 3.1, 0.62, fc="white", ec=GREEN, lw=1.6)
    ax.text(3.3, 1.92, "secp256k1 椭圆曲线", ha="center", va="center",
            fontsize=11.5, fontweight="bold", color=INK)
    box(ax, 9.7, 1.92, 3.5, 0.62, fc="white", ec=RED, lw=1.6)
    ax.text(9.7, 1.92, "ed25519 椭圆曲线（另一条曲线）", ha="center",
            va="center", fontsize=11.5, fontweight="bold", color=INK)

    arrow(ax, 3.3, 1.58, 3.3, 1.12, color=GREEN)
    arrow(ax, 9.7, 1.58, 9.7, 1.12, color=RED)
    ax.text(4.62, 1.35, "Keccak 取后 20 字节", ha="left", va="center",
            fontsize=9, color=GREEN)
    ax.text(8.38, 1.35, "公钥即地址", ha="right", va="center",
            fontsize=9, color=RED)

    box(ax, 3.3, 0.72, 3.6, 0.72, fc="white", ec=GREEN, lw=1.6)
    ax.text(3.3, 0.85, "0x + 40 位 hex", ha="center", va="center",
            fontsize=12, fontweight="bold", color=INK)
    ax.text(3.3, 0.55, "如 0x19a6f32F…Fab4", ha="center", va="center",
            fontsize=9, color=SUB)

    box(ax, 9.7, 0.72, 3.6, 0.72, fc="white", ec=RED, lw=1.6)
    ax.text(9.7, 0.85, "Base58 地址", ha="center", va="center",
            fontsize=12, fontweight="bold", color=INK)
    ax.text(9.7, 0.55, "一长串字母数字", ha="center", va="center",
            fontsize=9, color=SUB)

    ax.text(6.5, 0.14, "路径不同 + 曲线不同 = 两套互不相通的钥匙，但祖先都是同一颗种子",
            ha="center", va="center", fontsize=11.5, color=RED)

    save(fig, "wallet-multichain.png")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    fig_pipeline()
    fig_hd_tree()
    fig_multichain()
