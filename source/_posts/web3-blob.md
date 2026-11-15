---
title: blob：你的 L2 转账为什么只要几分钱
tags: [区块链, web3, Ethereum, L2, blob]
categories:
  - [区块链]
date: 2026-11-14
---

在 L2（比如 Arbitrum、Base）上转一笔账，手续费只要几分钱；同样的动作放到以太坊主网，动辄几美元。差出上百倍的价格不是 L2 在做慈善，而是一个叫 **blob** 的东西在 2024 年 3 月悄悄改写了"数据怎么上链"的规则。这篇文章就把这本账算清楚：blob 是什么、它凭什么便宜、为什么 18 天后会"消失"，以及它和 Rollup、Plasma 的生死有什么关系。

<!-- more -->

## blob 是什么

blob 是一种**新的交易类型（type 3）**：交易里可以携带一段“大块数据”（blob data），这段数据和普通 calldata 分开存储、分开计费。

打个比方。以前 L2 往 L1 寄数据，走的是 calldata——像把整批货单逐字抄在明信片上寄回去，按字数收钱，而且邮局要永久存档每一张；blob 相当于快递公司新开的**大件集装箱托运**：一口价，不按字数计费，18 天后快递柜清空，只留一张取件码（数据指纹）。

规格上：

- 每个 blob 约 **128 KiB**，即 4096 个 32 字节的 field element（KZG 承诺验证用的基本单元，细节不展开，知道它是给数据做“指纹”用的就行）；
- 每个 blob 固定消耗 **131072 data gas**——注意是固定值，不像 calldata 按字节线性计费。

## 独立费用市场

blob 有**自己的 base fee**，按 blob 的供需独立调节（机制类似 EIP-1559：用量高于目标就涨价，低于目标就降价），与普通 gas 的费用市场完全分开。这意味着：普通 gas 再拥堵，也不会把 blob 的价格顶上去——加油站和快递柜各定各的价，两套市场互不传染。
这个定价套路你在[《MEV 的另一半：合并后的出块拍卖》](https://lucifer.ren/blog/2026/11/13/web3-mev-supply-chain/ "MEV 的另一半：合并后的出块拍卖")里已经见过一次：排序权交给市场拍卖定价，blob 车厢也是同一个思想——稀缺资源，交给市场，而不是交给某个人拍脑袋。

## 数量：从 3/6 到 6/9

时间线摆一下：

- **2024 年 3 月 13 日**，Dencun 升级上线主网，EIP-4844（Proto-Danksharding）随之生效，引入 blob。初期每个 slot 的 blob 目标数 **3**、上限 **6**。
- **2025 年 5 月**，Pectra 升级通过 EIP-7691 把每块的 blob 容量翻倍：目标 **6**、上限 **9**——相当于 L2 的“高速路车道”直接拓宽。

## 保质期：18 天

blob 数据不是永久存储的：共识节点大约 **18 天**后会删除 blob 内容（链上只留下持久的数据指纹承诺）。

这看起来像缺陷，实际是精妙的设计权衡：18 天足够 L2 完成同步、足够欺诈证明在挑战期内被构建，但**省下了全节点永久存储的负担**——数据“可用过”，但不必“供着”。这就是 data availability（数据可用性）与 data storage（数据存储）的分离：快递柜保证你 18 天内随时能取件，但不负责帮你存一辈子。

## 为什么便宜：一本成本账

同样 128 KiB 数据，走两条路的成本差一个量级：

- **走 calldata**（blob 之前的 L2 老路）：按非零字节 16 gas/字节算，131072 字节 × 16 = 约 **200 万 gas**；
- **走 blob**：固定 **131072 gas**，直接便宜 **16 倍**。

而且差距还在拉大：Pectra 的 EIP-7623 又上调了“把 calldata 纯当数据用”的成本（引入 40 gas/字节的托底价，专治把 calldata 当廉价硬盘用的场景），进一步把数据发布往 blob 上赶。

用代码把这本账算清楚。我们要算的是：某 L2 每批 512 KiB 的压缩交易数据发回 L1，三条路线——老 calldata、Pectra 后的 calldata 托底价、blob——各花多少钱。假设 ETH 价格 3000 美元、gas 单价 10 gwei，所有路线用同一单价以保证对比公平：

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

**代码说明**：

- `BATCH_BYTES`：假设某 L2 每批向 L1 发布 512 KiB 压缩后的交易数据（真实 L2 的批量大小各异，这里取个好算的整数）。
- 三条路线：全走 calldata（16 gas/字节，4844 之前的现实）、同一条路按 EIP-7623 的 40 gas/字节托底价重算（Pectra 之后的新现实）、以及全装进 blob（每 128 KiB 一个、每个固定 131072 gas）。
- `-(-a // b)` 是 Python 里不引入库就能向上取整的小技巧。
- gas 单价对两条路线统一用 10 gwei，让对比只反映“机制差异”而非“行情差异”；现实中 blob 的 base fee 独立浮动，行情好时比这个假设还要便宜得多。

**运行结果**：

```
=== L2 一批 512 KiB 数据上 L1 的成本对账 ===

路线一(经典):    全走 calldata, 524288 字节 x 16 gas = 8,388,608 gas, 约 251.66 美元
路线一(Pectra后): 同一条路, 按 EIP-7623 托底 40 gas/字节 = 20,971,520 gas, 约 629.15 美元
路线二(blob):    4 个 blob x 131072 gas = 524,288 gas, 约 15.73 美元

calldata(16 gas/字节) 是 blob 的 16 倍
calldata(40 gas/字节托底) 是 blob 的 40 倍
```

同一批 512 KiB 数据，calldata 要 838 万 gas（约 251 美元），blob 只要 52 万 gas（约 15 美元）——16 倍的差距；再算上 EIP-7623 对纯数据 calldata 的惩罚性托底价，差距拉到 40 倍。L2 把省下来的钱让利给用户，就是“一笔转账几分钱”的由来。（顺带一提，这笔账里用到的 gas 机制——base fee、小费、计费规则——在[《Gas：链上一切行为的价格标签》](https://lucifer.ren/blog/2026/10/30/web3-gas/ "Gas：链上一切行为的价格标签")里有完整拆解。）

![同一批 512 KiB 数据发回 L1 的成本对比：blob 几乎贴地，calldata 贵 16 到 40 倍](https://lucifer.ren/blog/images/web3/blob-vs-calldata.png)

## 还债：L2 那篇欠的“数据可用性”

还记得[《从零实现区块链 - 侧链与L2》](https://lucifer.ren/blog/2025/02/29/web3-l2-from-zero/ "从零实现区块链 - 侧链与L2")里两次自我声明吗？一次说 Plasma“数据可用性问题也让它逐渐被 Rollup 取代”，一次在迷你 Rollup 实现后说“忽略了 Merkle Tree、数据可用性和完整欺诈证明的细节”。这里就是答案。

**Rollup 的工作方式是把用户交易在链下执行，但把压缩后的交易数据发布到 L1。**这些数据放哪？Dencun 之前放 calldata，Dencun 之后放 blob。只要数据摆在一个所有人都能读的地方（由 L1 的共识保证可获取），任何人就能根据这批数据独立重放、验证 Rollup 的状态根是否诚实——Optimistic Rollup 的欺诈证明、ZK Rollup 的有效性证明，全都建立在“数据公开可查”之上。

打个比方：Rollup 把账本摊在广场上，人人都能抄一份回去对账；Plasma 当年把账本锁在运营者自家抽屉里，用户看不到自己的余额依据，退出就得靠复杂的挑战机制——抽屉一锁死，挑战期就是一场灾难。**Plasma 死于数据可用性无法保证，Rollup 活下来靠的是把数据押在 L1 上，blob 则让这份“保险费”从 251 美元降到 15 美元。**这就是数据可用性这四个字在两条技术路线生死之间的分量。


## 总结

blob 的故事一句话收尾：**给 L2 的数据修了一条专用车道，用独立市场定价，便宜 16 倍起步，18 天后自动清空。**

- 每个 blob 约 128 KiB，固定消耗 131072 data gas，比 calldata 便宜 16 倍起步（EIP-7623 托底价之后拉到 40 倍）；
- 每 slot 目标 3/上限 6，Pectra 之后拓到 6/9，未来 Danksharding 还会继续加车道；
- 18 天保质期 = 数据可用性与数据存储的分离——保证你随时能取件，但不负责替你存一辈子；
- Rollup 把压缩交易数据放进 blob、用 L1 的共识保证可获取——这是它替代 Plasma 的根本原因，也是 L2 那篇两次免责声明的正式销账。

下次你在 L2 上看到"手续费 0.001 美元"，你就知道是谁在背后扛住了成本。

## 相关阅读

- [《从零实现区块链 - 侧链与L2》](https://lucifer.ren/blog/2025/02/29/web3-l2-from-zero/ "从零实现区块链 - 侧链与L2")：Rollup 与 Plasma 的背景篇，"数据可用性"两次免责声明的原主
- [《Gas：链上一切行为的价格标签》](https://lucifer.ren/blog/2026/10/30/web3-gas/ "Gas：链上一切行为的价格标签")：base fee、小费、计费规则的完整拆解
- [《MEV 的另一半：合并后的出块拍卖》](https://lucifer.ren/blog/2026/11/13/web3-mev-supply-chain/ "MEV 的另一半：合并后的出块拍卖")：同一个"稀缺资源交给市场拍卖定价"思想的另一半——排序权的拍卖
