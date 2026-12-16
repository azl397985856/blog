---
title: blob：你的 L2 转账为什么只要几分钱
tags: [区块链, web3, Ethereum, L2, blob]
categories:
  - [区块链]
date: 2026-11-14
---

先说两个词。以太坊主网也叫 L1，是全球共用、最安全也最贵的公共账本。L2（二层网络）架在主网之上，替主网处理交易：你的转账先在 L2 上处理，又快又便宜，L2 再定期把压缩后的账本交回主网。Arbitrum、Base 都是 L2，这套体系怎么从零搭起来，[《从零实现区块链 - 侧链与L2》](https://lucifer.ren/blog/2025/03/01/web3-l2-from-zero/ "从零实现区块链 - 侧链与L2")里完整写过一遍。

在 L2 上转一笔账，手续费只要几分钱；同样的动作放到主网，动辄几美元。差出上百倍，靠的是一个叫 blob 的东西，2024 年 3 月上线，改写了"数据怎么上链"的规则。这篇文章算这笔账：blob 是什么、凭什么便宜、为什么 18 天后会消失，以及它和 Rollup、Plasma 这两代方案（两个名字后文都会解释）的关系。

<!-- more -->

## blob 是什么

L2 处理完一批交易，必须把"这批交易长什么样"的原始数据交回主网存档：主网上的任何人都得能照着这份数据自己重算一遍，才敢相信 L2 没动手脚。这份回传的数据放在哪，是整篇文章的主角。

2024 年 3 月之前，这份数据只能塞进交易的 calldata 里。calldata 是交易自带的"备注栏"：随交易一起上链，每个字节都收钱，而且主网节点要把每个字节永久存档，哪怕这份数据只在核账那几天有用。

blob 是一种新的交易类型（type 3）。以太坊给不同格式的交易编了号，普通转账走老格式，type 3 允许交易额外携带一段大块数据（blob data），和 calldata 分开存储、分开计费：按个收固定费用，数据只保留约 18 天，之后删除，链上只留一个数据指纹。

## 规格速览

两条核心规格：

- 每个 blob 约 128 KiB，即 4096 个 32 字节的 field element（域元素）。blob 的数据指纹由一种叫 KZG 的密码学承诺算法生成，细节不展开，知道它是给数据做"指纹"用的就行。以太坊官方路线图对 blob 的介绍看[这里](https://ethereum.org/zh/roadmap/danksharding/ "以太坊官方路线图：Danksharding 与 blob")，KZG 的官方解释也在同一页。
- 每个 blob 固定消耗 131072 data gas，是固定值，不像 calldata 按字节线性计费。gas 是链上一切操作的计价单位，[《Gas：链上一切行为的价格标签》](https://lucifer.ren/blog/2026/10/30/web3-gas/ "Gas：链上一切行为的价格标签")整篇都在拆它；blob 用的是单独的一块表（data gas），不占普通 gas。

## 独立费用市场

blob 有自己的 base fee。base fee（基础费）是区块按拥挤程度自动算出的起步价，机制在[《Gas：链上一切行为的价格标签》](https://lucifer.ren/blog/2026/10/30/web3-gas/ "Gas：链上一切行为的价格标签")里讲过。blob 的起步价按 blob 自己的供需调节（机制类似 EIP-1559：用量高于目标就涨价，低于目标就降价；EIP 是以太坊的升级提案编号，每个协议改动都有一个），和普通 gas 的费用市场完全分开：普通 gas 再拥堵，也不会把 blob 的价格顶上去。[《MEV 的另一半：合并后的出块拍卖》](https://lucifer.ren/blog/2026/11/13/web3-mev-supply-chain/ "MEV 的另一半：合并后的出块拍卖")里排序权的定价是同一个思路：稀缺资源交给市场。

## 数量：从 3/6 到 6/9

slot 是以太坊的出块节拍，大约每 12 秒一拍。每一拍链上能装的 blob 数量有上限，所有 L2 抢这份配额。

Dencun、Pectra 是两次全网升级的代号（以太坊习惯给每次升级起名字，类似手机系统的大版本号）：

- 2024 年 3 月 13 日，Dencun 升级上线主网，EIP-4844（Proto-Danksharding）随之生效，引入 blob。Proto-Danksharding 是"Danksharding 的预热版"，Danksharding 是以太坊官方路线图里未来把 blob 配额再放大几十倍的完整方案，名字取自两位研究者 Proto 和 Dankrad。初期每个 slot 的 blob 目标数是 3、上限 6。
- 2025 年 5 月，Pectra 升级通过 EIP-7691 把每块的 blob 容量翻倍：目标 6、上限 9。

## 保质期：18 天

blob 数据不是永久存储的：共识节点（负责保管链数据、参与出块验证）大约 18 天后会删除 blob 内容，链上只留下数据指纹承诺。

这是故意的：18 天足够 L2 完成同步、足够欺诈证明在挑战期内被构建，同时省下了全节点（自己存着完整链数据的节点）永久存储的负担。数据只要"可用过"，不必一直存着，这就是 data availability（数据可用性）和 data storage（数据存储）的分开。

## 为什么便宜：算笔账

同样一批数据：走 calldata，每个字节收 16 gas；装进 blob，131072 个字节固定收 131072 gas，摊到每个字节只合 1 gas，差 16 倍。而且差距还在拉大：2025 年的 Pectra 升级里有张工单 EIP-7623，专门上调"把 calldata 纯当数据硬盘用"的价格（引入 40 gas/字节的托底价），差距拉到 40 倍。L2 省下的这笔钱，就是"一笔转账几分钱"的由来。

用代码把这笔账算一遍。某 L2 每批 512 KiB 的压缩交易数据发回 L1，三条路线（老 calldata、Pectra 后的 calldata 托底价、blob）各花多少钱？假设 ETH 价格 3000 美元、gas 单价 10 gwei（gwei 是 gas 的计价小单位，1 ETH = 10 亿 gwei），所有路线用同一单价以保证对比公平：

```python
"""
blob vs calldata：L2 把一批压缩后的交易数据发回 L1，两条路线各花多少 gas？
EIP-4844：每个 blob 约 128KiB，固定消耗 131072 data gas
"""

ETH_PRICE_USD = 3000.0  # 假设 ETH 价格 3000 美元（写作时的假设值，仅供换算）
GAS_PRICE_GWEI = 10.0   # 假设 gas 单价 10 gwei（两条路线用同一单价，保证对比公平）

BLOB_GAS = 131072          # 每个 blob 固定消耗 131072 gas（EIP-4844）
BLOB_SIZE = 128 * 1024     # 每个 blob 约 128 KiB = 4096 个 32 字节 field element
CALLDATA_GAS = 16          # calldata 非零字节单价：16 gas/字节
CALLDATA_FLOOR = 40        # EIP-7623（Pectra）后纯数据型交易的 calldata 托底单价
BATCH_BYTES = 512 * 1024   # L2 每批向 L1 发布 512 KiB 压缩后的交易数据

def usd(gas):
    """把 gas 换算成美元：gas * gwei 单价 * 1e-9(换算成 ETH) * ETH 价格"""
    return gas * GAS_PRICE_GWEI * 1e-9 * ETH_PRICE_USD

calldata_gas_old = BATCH_BYTES * CALLDATA_GAS    # 老路：数据全塞 calldata
calldata_gas_new = BATCH_BYTES * CALLDATA_FLOOR  # EIP-7623 之后同一条老路的托底价
blob_count = -(-BATCH_BYTES // BLOB_SIZE)        # 需要几个 blob（向上取整）
blob_gas = blob_count * BLOB_GAS

print("=== L2 一批 512 KiB 数据上 L1 的成本对账 ===\n")
print(f"路线一(经典):    全走 calldata, {BATCH_BYTES} 字节 x {CALLDATA_GAS} gas "
      f"= {calldata_gas_old:,} gas, 约 {usd(calldata_gas_old):.2f} 美元")
print(f"路线一(Pectra后): 同一条路, 按 EIP-7623 托底 {CALLDATA_FLOOR} gas/字节 "
      f"= {calldata_gas_new:,} gas, 约 {usd(calldata_gas_new):.2f} 美元")
print(f"路线二(blob):    {blob_count} 个 blob x {BLOB_GAS} gas "
      f"= {blob_gas:,} gas, 约 {usd(blob_gas):.2f} 美元\n")
print(f"calldata(16 gas/字节) 是 blob 的 {calldata_gas_old / blob_gas:.0f} 倍")
print(f"calldata(40 gas/字节托底) 是 blob 的 {calldata_gas_new / blob_gas:.0f} 倍")
```

代码说明：

- `BATCH_BYTES`：假设某 L2 每批向 L1 发布 512 KiB 压缩后的交易数据（真实 L2 的批量大小各异，这里取个好算的整数）。
- `-(-a // b)` 是 Python 里不引入库就能向上取整的小技巧。
- gas 单价对各条路线统一用 10 gwei，让对比只反映"机制差异"而非"行情差异"；现实中 blob 的 base fee 独立浮动，行情好时比这个假设还要便宜得多。

运行结果：

```
=== L2 一批 512 KiB 数据上 L1 的成本对账 ===

路线一(经典):    全走 calldata, 524288 字节 x 16 gas = 8,388,608 gas, 约 251.66 美元
路线一(Pectra后): 同一条路, 按 EIP-7623 托底 40 gas/字节 = 20,971,520 gas, 约 629.15 美元
路线二(blob):    4 个 blob x 131072 gas = 524,288 gas, 约 15.73 美元

calldata(16 gas/字节) 是 blob 的 16 倍
calldata(40 gas/字节托底) 是 blob 的 40 倍
```

同一批数据，calldata 要 251 美元，blob 只要 15 美元。

![同一批 512 KiB 数据发回 L1 的成本对比：blob 几乎贴地，calldata 贵 16 到 40 倍](https://lucifer.ren/blog/images/web3/blob-vs-calldata.png)

## 还债：L2 那篇欠的"数据可用性"

[《从零实现区块链 - 侧链与L2》](https://lucifer.ren/blog/2025/03/01/web3-l2-from-zero/ "从零实现区块链 - 侧链与L2")里有两次自我声明：一次说 Plasma"数据可用性问题也让它逐渐被 Rollup 取代"，一次在迷你 Rollup 实现后说"忽略了 Merkle Tree、数据可用性和完整欺诈证明的细节"。这里补上。

Rollup 把用户交易放在链下执行，但把压缩后的交易数据发布到 L1。Dencun 之前放 calldata，之后放 blob。只要数据放在一个所有人都能读的地方（由 L1 的共识保证可获取），任何人都能根据这批数据独立重放，验证 Rollup 的状态根（整本账算完后压缩出的"总校验码"，账本差一笔它就对不上）是否诚实。Optimistic Rollup（先默认记账人老实，留一段挑战期供人举报）的欺诈证明、ZK Rollup（附一份数学证明自证清白）的有效性证明，全都建立在"数据公开可查"之上。

Plasma 当年把交易数据留在运营者自己手里，用户看不到自己余额的依据，退出只能靠复杂的挑战机制，所以被 Rollup 取代。blob 把 Rollup 这笔"数据押在 L1"的成本从 251 美元降到了 15 美元。

## 总结

blob 给 L2 的数据单独定了价：比 calldata 便宜 16 倍起步，18 天后自动清空。

- 每个 blob 约 128 KiB，固定消耗 131072 data gas，比 calldata 便宜 16 倍起步，EIP-7623 托底价之后拉到 40 倍；
- 每 slot 目标 3、上限 6，Pectra 之后拓到 6、9，未来 Danksharding 还会继续增加配额；
- 18 天保质期：数据可用和数据存储分开；
- Rollup 把压缩交易数据放进 blob，由 L1 的共识保证可获取，这是它替代 Plasma 的根本原因。

## 相关阅读

- [《从零实现区块链 - 侧链与L2》](https://lucifer.ren/blog/2025/03/01/web3-l2-from-zero/ "从零实现区块链 - 侧链与L2")：Rollup 与 Plasma 的背景篇
- [《Gas：链上一切行为的价格标签》](https://lucifer.ren/blog/2026/10/30/web3-gas/ "Gas：链上一切行为的价格标签")：base fee、小费、计费规则的完整拆解
- [《MEV 的另一半：合并后的出块拍卖》](https://lucifer.ren/blog/2026/11/13/web3-mev-supply-chain/ "MEV 的另一半：合并后的出块拍卖")：排序权怎么交给市场定价
- [以太坊官方路线图：Danksharding 与 blob](https://ethereum.org/zh/roadmap/danksharding/ "以太坊官方路线图：Danksharding 与 blob")：blob、KZG、Proto-Danksharding 的官方介绍（中文）
