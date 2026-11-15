#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
生成《账户抽象：把 EOA 升级成智能合约账户》(web3-account-abstraction.md) 的 3 张示意图。

风格约定与 tools/web3-mev-supply-chain-figs.py 保持一致：
- 配色 #e8554e / #1fa06b / #3d6a99 / #2e3a46，白底，去坐标轴框，dpi=150
输出：source/images/web3/aa-*.png
运行：python3 tools/web3-account-abstraction-figs.py
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyBboxPatch, FancyArrowPatch, Rectangle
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


def arrow(ax, x0, y0, x1, y1, color, lw=2.2, style="-|>", ms=18, ls="-"):
    ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1), arrowstyle=style,
                                 mutation_scale=ms, color=color, lw=lw,
                                 linestyle=ls, zorder=2,
                                 shrinkA=0, shrinkB=0))


def clean(ax):
    ax.set_xticks([])
    ax.set_yticks([])
    for s in ax.spines.values():
        s.set_visible(False)


def door(ax, cx, base_y, w, h, color, smart=False):
    """画一扇门：矩形门板 + 门框 + 门锁圆钮；smart=True 时画智能锁面板"""
    ax.add_patch(Rectangle((cx - w / 2, base_y), w, h, facecolor="white",
                           edgecolor=color, lw=2.4, zorder=3))
    ax.add_patch(Rectangle((cx - w / 2 - 0.18, base_y - 0.18), w + 0.36, h + 0.18,
                           facecolor="none", edgecolor=color, lw=1.2, zorder=2))
    if smart:
        ax.add_patch(FancyBboxPatch((cx - w / 2 + 0.18, base_y + h * 0.42), 0.55, 0.95,
                                    boxstyle="round,pad=0.06", facecolor=color,
                                    edgecolor=color, lw=1.5, zorder=4))
        ax.add_patch(Circle((cx - w / 2 + 0.455, base_y + h * 0.42 + 0.62), 0.13,
                            facecolor="white", edgecolor=color, lw=1.2, zorder=5))
    else:
        ax.add_patch(Circle((cx - w / 2 + 0.35, base_y + h * 0.5), 0.16,
                            facecolor=color, edgecolor=color, lw=1.2, zorder=5))


def key(ax, cx, cy, s, color):
    """画一把钥匙：圆环 + 杆 + 两个齿"""
    ax.add_patch(Circle((cx, cy), 0.22 * s, facecolor="none", edgecolor=color,
                        lw=2.6, zorder=4))
    ax.plot([cx + 0.22 * s, cx + 1.15 * s], [cy, cy], color=color, lw=2.6,
            zorder=4, solid_capstyle="round")
    ax.plot([cx + 0.85 * s, cx + 0.85 * s], [cy, cy - 0.22 * s], color=color,
            lw=2.6, zorder=4, solid_capstyle="round")
    ax.plot([cx + 1.05 * s, cx + 1.05 * s], [cy, cy - 0.3 * s], color=color,
            lw=2.6, zorder=4, solid_capstyle="round")


# ---------------------------------------------------------------- fig 1
def fig_userop_flow():
    fig, ax = plt.subplots(figsize=(12.8, 5.8))
    ax.set_xlim(0, 12.8)
    ax.set_ylim(0, 10)
    clean(ax)

    ax.text(6.4, 9.3, "ERC-4337：一次“链上外卖”的完整旅程", ha="center",
            fontsize=19, color=INK, fontweight="bold")

    roles = [
        (1.5,  "你写订单",   "UserOperation", "意图单：想干嘛 + 签名", RED),
        (4.0,  "跑腿小哥",   "Bundler",       "抢单合并配送，垫付 gas", BLUE),
        (6.5,  "外卖平台",   "EntryPoint",    "验签、防重放、调度执行", INK),
        (9.0,  "会员免运费", "Paymaster",     "配送费我出，事后收 USDC", "#8a93a0"),
        (11.5, "智能门锁",   "Account",       "validateUserOp 自定规则", GREEN),
    ]
    bw, bh, y0 = 1.95, 2.9, 4.4
    for i, (x, cn, en, desc, color) in enumerate(roles):
        ax.add_patch(FancyBboxPatch((x - bw / 2, y0), bw, bh,
                                    boxstyle="round,pad=0.14",
                                    facecolor="#ffffff", edgecolor=color,
                                    lw=2.6, zorder=3))
        ax.text(x, y0 + bh - 0.55, cn, ha="center", fontsize=15, color=color,
                fontweight="bold", zorder=4)
        ax.text(x, y0 + bh - 1.3, f"＝ {en}", ha="center", fontsize=12.5,
                color=INK, fontweight="bold", zorder=4)
        ax.text(x, y0 + bh - 2.1, desc, ha="center", fontsize=9, color=SUB,
                zorder=4)
        if i < 4:
            x1 = roles[i + 1][0]
            arrow(ax, x + bw / 2 + 0.08, y0 + bh / 2, x1 - bw / 2 - 0.08,
                  y0 + bh / 2, INK, lw=2.4, ms=16)

    steps = ["① 提交订单", "② 打包上链", "③ 核验订单", "④ 代付运费"]
    for (x0, x1, lab) in zip([r[0] for r in roles][:-1], [r[0] for r in roles][1:], steps):
        ax.text((x0 + x1) / 2, y0 + bh + 0.75, lab, ha="center", fontsize=12,
                color=INK, fontweight="bold")

    ax.add_patch(FancyBboxPatch((1.2, 1.15), 10.4, 1.9,
                                boxstyle="round,pad=0.14", facecolor="#eef1f5",
                                edgecolor=SUB, lw=1.2, zorder=2))
    ax.text(6.4, 2.55, "全程你的 ETH 余额可以是 0：gas 从 EntryPoint 里的预存款扣（运费早充值过了）",
            ha="center", fontsize=12, color=INK, fontweight="bold")
    ax.text(6.4, 1.6, "真实顺序：平台先验完全部订单再统一执行；有订单验签失败，整笔 bundle 回滚、小哥白跑",
            ha="center", fontsize=10.5, color=SUB)

    save(fig, "aa-userop-flow.png")


# ---------------------------------------------------------------- fig 2
def fig_eoa_vs_contract():
    fig, axes = plt.subplots(1, 2, figsize=(12.2, 5.8))
    for ax in axes:
        ax.set_xlim(0, 10)
        ax.set_ylim(0, 10)
        clean(ax)

    # ---- 左：EOA 旧门锁 ----
    ax = axes[0]
    ax.text(5, 9.4, "EOA：一把钥匙管一切的旧门锁", ha="center", fontsize=17,
            color=INK, fontweight="bold")
    door(ax, 2.2, 2.0, 2.2, 3.9, RED)
    key(ax, 4.4, 7.6, 1.0, RED)
    ax.text(5.9, 7.6, "一把钥匙 ＝ 全部权限", ha="left", fontsize=11.5,
            color=RED, fontweight="bold", va="center")
    sins = [("钥匙丢了 ＝ 家没了", "没有挂失补办，换钥匙 ＝ 搬家"),
            ("交物业费只收现金", "gas 只能用 ETH 付"),
            ("进门规则只有一种", "签名对就放行，没地方写规则")]
    for i, (head, sub) in enumerate(sins):
        y = 5.6 - i * 1.8
        ax.text(4.4, y, "× " + head, ha="left", fontsize=12,
                color=RED, fontweight="bold")
        ax.text(4.4, y - 0.55, sub, ha="left", fontsize=10, color=SUB)
    ax.text(2.2, 0.7, "出厂焊死，没有接口", ha="center", fontsize=11,
            color=RED, fontweight="bold")

    # ---- 右：智能合约账户 ----
    ax = axes[1]
    ax.text(5, 9.4, "智能合约账户：可编程的智能门锁", ha="center", fontsize=17,
            color=INK, fontweight="bold")
    door(ax, 5.0, 1.3, 2.2, 3.9, GREEN, smart=True)
    ax.text(5.0, 0.75, "规则写在合约里，链上强制执行", ha="center",
            fontsize=11, color=GREEN, fontweight="bold")
    feats = [("社交恢复", "钥匙丢了，5 个保管人\n3 个点头配把新钥匙"),
             ("限额白名单", "“小孩只能进书房”\n终于能写进锁里"),
             ("gas 代付", "物业费代缴，\n甚至完全免单")]
    for i, (tag, desc) in enumerate(feats):
        x = 2.0 + i * 3.0
        ax.add_patch(FancyBboxPatch((x - 1.35, 6.0), 2.7, 2.3,
                                    boxstyle="round,pad=0.1",
                                    facecolor="#eaf1f8" if i != 1 else "#d8e8e2",
                                    edgecolor=GREEN, lw=2.0, zorder=3))
        ax.text(x, 7.75, tag, ha="center", fontsize=12.5,
                color=GREEN, fontweight="bold", zorder=4)
        ax.text(x, 6.85, desc, ha="center", fontsize=9.2, color=INK, zorder=4)
        arrow(ax, x, 5.9, 5.0 + (x - 5.0) * 0.24, 5.35, GREEN, lw=1.8, ms=14)

    save(fig, "aa-eoa-vs-contract.png")


# ---------------------------------------------------------------- fig 3
def fig_social_recovery():
    fig, ax = plt.subplots(figsize=(11.2, 6.6))
    ax.set_xlim(0, 11.2)
    ax.set_ylim(0, 10)
    clean(ax)

    ax.text(5.6, 9.5, "社交恢复：5 个保管人，3 个点头换新钥匙", ha="center",
            fontsize=19, color=INK, fontweight="bold")

    # 账户（家）
    ax.add_patch(FancyBboxPatch((3.1, 7.6), 5.0, 1.4,
                                boxstyle="round,pad=0.14", facecolor="#ffffff",
                                edgecolor=INK, lw=2.4, zorder=3))
    ax.text(5.6, 8.55, "你的账户合约（资产挂账户名下）", ha="center",
            fontsize=13, color=INK, fontweight="bold", zorder=4)
    ax.text(5.6, 7.95, "转账入口只认 owner 的签名", ha="center", fontsize=10.5,
            color=SUB, zorder=4)

    # 5 个 guardian
    xs = [1.3, 3.45, 5.6, 7.75, 9.9]
    names = ["闺蜜", "弟弟", "旧手机备份", "机构 A", "机构 B"]
    votes = [True, True, False, True, False]
    for x, n, v in zip(xs, names, votes):
        if v:
            ax.add_patch(Circle((x, 4.7), 0.86, facecolor=GREEN,
                                edgecolor="#157a52", lw=2.0, zorder=3))
            # 对勾用线段画（PingFang SC 没有 ✓ 字形）
            ax.plot([x - 0.3, x - 0.08, x + 0.34], [4.88, 4.62, 5.08],
                    color="white", lw=2.8, zorder=4, solid_capstyle="round")
            ax.text(x, 4.28, n, ha="center", va="center", fontsize=9.5,
                    color="white", zorder=4)
            arrow(ax, 5.6 + (x - 5.6) * 0.16, 7.55, x, 5.72, GREEN, lw=2.0,
                  ms=15)
        else:
            ax.add_patch(Circle((x, 4.7), 0.72, facecolor="#f2f4f7",
                                edgecolor=SUB, lw=1.8, zorder=3))
            ax.text(x, 4.7, n, ha="center", va="center", fontsize=9.5,
                    color=SUB, zorder=4)
    ax.text(5.6, 3.35, "阈值 3/5：凑够 3 个 guardian 签名，进入宽限期（3 天，链上公开可查）",
            ha="center", fontsize=12, color=GREEN, fontweight="bold")

    # 换钥匙结果
    arrow(ax, 5.6, 3.1, 5.6, 2.55, GREEN, lw=2.6, ms=20)
    ax.add_patch(FancyBboxPatch((2.9, 1.4), 5.4, 1.1,
                                boxstyle="round,pad=0.12", facecolor="#d8e8e2",
                                edgecolor=GREEN, lw=2.4, zorder=3))
    ax.text(5.6, 1.95, "换上新钥匙，旧钥匙作废；资产原地不动", ha="center",
            fontsize=12.5, color=INK, fontweight="bold", zorder=4)

    # 红色警示（底部一行，避免与方框相撞）
    ax.text(5.6, 0.55, "guardian 只能换锁、搬不走家里的东西；现任 owner 可一票否决恢复请求",
            ha="center", fontsize=11.5, color=RED, fontweight="bold")

    save(fig, "aa-social-recovery.png")


if __name__ == "__main__":
    fig_userop_flow()
    fig_eoa_vs_contract()
    fig_social_recovery()
