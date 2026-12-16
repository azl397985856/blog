---
title: MEV 的另一半：合并后的出块拍卖
tags: [区块链, web3, MEV, Ethereum]
categories:
  - [区块链]
date: 2026-11-13
---

上一篇[《Web3 的 Anti MEV：深入剖析“夹”与反制之道》](https://lucifer.ren/blog/2025/07/06/web3-mev/ "Web3 的 Anti MEV：深入剖析“夹”与反制之道")模拟了一次三明治攻击：攻击者盯着 mempool（所有已发出、还没被打包上链的交易都先放在这里，内容人人可见），往里插抢跑交易，夹走 40 USDT（锚定美元的稳定币，约 1 USDT 兑 1 美元），运作细节那一篇讲过。整个过程矿工都看得见。那篇文章里的出块人，还叫矿工。

问题是，2022 年 9 月以太坊合并（The Merge）转入 PoS（权益证明）之后，链上已经没有矿工了。出块不再靠算力竞争，改成先质押 32 ETH（以太坊网络自己的币），每 12 秒随机选一位验证者出块。于是有了两个问题：现在到底谁在排序交易？三明治赚走的 MEV，又被谁分走了？

答案：排序权被拆成了四个角色，Searcher 找机会、Builder 打包报价、Relay 中转担保、Validator 签字收钱，每 12 秒办一场拍卖，决定这个位置归谁。你常听说的 blob（让 L2 转账只要几分钱的那次升级，L2 是架在以太坊之上、替主网分担交易量的第二层网络）用的是同一个思路，都把稀缺资源交给拍卖，那部分是另一篇的内容，见文末相关阅读。

本文用一段可直接运行的 Python 模拟，把一场 MEV-Boost 拍卖的分账跑一遍。

<!-- more -->

## 合并之前：矿工出块

合并之前，以太坊和比特币一样是 PoW（工作量证明）：全网矿机比谁先算出一道难题的答案，也就是找到一个合法的 nonce（区块里专门用来调哈希的数），赢家拿到这个块的出块权、块奖励和手续费。

矿工拿到出块权，同时就决定了哪些交易能进块、这些交易的先后顺序。上一篇里的三明治，靠的就是这个顺序权。MEV 当年的全称叫 Miner Extractable Value，矿工可提取价值。以太坊官方文档对 MEV 的定义看[这里](https://ethereum.org/zh/developers/docs/mev/ "最大可提取价值 (MEV)")。

PoW 的问题是费电，安全性也要靠算力堆出来：想搞垮网络，先得买下全网一大半的算力。

## 合并之后：改成质押加随机抽取

合并之后，出块逻辑变成三步：

- **第一步，先质押**：想参与出块，先质押 32 ETH。作恶（比如给两个分叉同时签名）会被罚没（slashing），这笔 ETH 直接销毁，没人收得到。
- **第二步，每 12 秒随机选一位出块人**：12 秒一个 slot，32 个 slot 组成一个 epoch（约 6.4 分钟）。每个 slot 开始，协议用 RANDAO（由验证者们预先提交的随机数种子混合出来的随机数）从活跃验证者里抽出一位当 proposer（出块人）。
- **第三步，其他人投票**：没被抽中的验证者组成委员会，对 proposer 的区块做 attest（证明），票数够了区块才算最终确认。


### 到底变了什么

出块方式换了，跟 MEV 有什么关系？

一共换了四样东西：

- **① 出块的人换了**：从常年跑矿机的职业矿工，变成每 12 秒轮值一次的普通验证者，可能就是某个用户家里跑验证节点的一台小机器。

- **② 轮值的人既没能力也没时间夹你**：一个 slot 只有 12 秒，一个人可能几个月才轮上一次。扫描 mempool、监控 DEX（去中心化交易所，兑换直接发生在流动性池里，池子是把两种代币锁在一起、按公式自动报价的合约）价差、排交易顺序、拼低延迟网络，这些活一台家用机器干不过专业机构。于是排序的活外包出去了。

- **③ MEV 从副业变成一条产业链**：以前矿工一肩挑，找机会、打包、排序、上链全是自己干。现在拆成四个角色：Searcher 找机会、Builder 打包、Relay 中转担保、Validator 收最高出价。

- **④ 安全性的来源换了**：以前攻击网络的成本是买矿机，买了还能转卖；现在的成本是质押金，作恶被抓就直接销毁。

![PoW 与 PoS 的出块方式对比：左边矿机比算力，右边验证者随机轮值](https://lucifer.ren/blog/images/web3/mev-pow-vs-pos.png)

### 当值者只做一件事

proposer 的活只有一件：从收到的候选区块里挑一个最好的，签个名，广播出去。

组装区块（扫描交易、排顺序）的活，proposer 默认不自己干，而是外包出去。原因在下一节。

## MEV 供应链：四个角色

随着 DeFi（去中心化金融，把兑换、借贷这些金融服务直接搬到链上，[站内的 DeFi 一篇](https://lucifer.ren/blog/2025/08/14/web3-defi/ "探索 DeFi 借贷与收益率交易的无限潜力")有展开）发展，MEV 的提取越来越专业，拼的是低延迟网络、私人订单流和排序算法。如果每个验证者都为了 MEV 自建一套这样的基础设施，结果是共识层被 MEV 绑架，小验证者出局，质押（staking，把币锁进网络换取出块资格，[Swap 一文](https://lucifer.ren/blog/2025/03/28/web3-swap-staking/ "Web3 金融的基石 - Swap 和 Staking")讲过）向巨头集中。

于是有了 PBS（Proposer-Builder Separation，提议者-构建者分离）：把排序权从共识层剥离出去，拆成四个角色分工。

### Searcher：找机会的人

Searcher（搜索者）就是上一篇里夹你的那批人：扫描 mempool、监控 DEX 价差、盯着借贷协议的清算机会（借款人抵押品不够值钱时会被强制变卖，动手清算的人赚一笔罚金）。发现机会后，它构造一个 bundle：若干笔交易捆在一起提交，要么全部执行，要么全部回滚。

上一篇里的攻击者最怕夹到一半被打断：买入成交了，卖出却没成。bundle 没有这个问题，包内任何一笔失败，整个包回滚，Searcher 最多白花点 gas（链上手续费）。

### Builder：组装区块，出价

Builder（构建者）收集各家 Searcher 的 bundle，再混上普通用户的交易，组装成利润最大的区块，然后向 proposer 报价。

区块里能提取的 MEV，大头通过出价给 proposer，出价越高越容易中标，Builder 自己只留一小部分。现实里头部 Builder 之间竞争激烈，利润率很薄。

### Relay：验区块，传报价

Relay（中继）是 Builder 和 proposer 之间的中间人，解决的是一个信任问题。proposer 不敢在没见过区块内容的情况下签名，区块无效它会害自己被罚没质押金；Builder 也不愿在签名前交出区块内容，否则策略会被抄。

Relay 的做法分两步。先验证 Builder 的区块有效、报价属实，然后只把出价金额和区块哈希交给 proposer。proposer 对着哈希签名，签完 Relay 才公开区块内容。哈希由区块内容算出，内容改一个字节哈希就对不上，所以 proposer 不会签到无效区块，Builder 的内容在签名前也不会泄露。

### Validator：谁出价高就签谁

最后是共识层的验证者。轮到他出块的那 12 秒，他看谁报价高就签谁的区块头。MEV 的大头以出价的形式流向他，他不承担任何 MEV 竞争的成本。

### 串起来

```
Searcher（找 MEV，造 bundle）
      │ bundle
      ▼
Builder（组区块，出高价）
      │ 报价 + 区块哈希
      ▼
Relay（验货，当中立信箱）
      │ 最高报价
      ▼
Validator/Proposer（盲签，收钱）
```

![MEV 供应链四个角色：bundle 从 Searcher 流向 Validator，出价的大头流向 Validator](https://lucifer.ren/blog/images/web3/mev-supply-chain.png)

PBS 做的事是把共识层和 MEV 解耦：验证者只要老实签名就能拿到 MEV 收入，共识层不用为了 MEV 变复杂，也不会因此中心化。

## MEV-Boost：事实上的标配

PBS 目前不是以太坊协议内置的，靠一个链下软件实现，叫 MEV-Boost。它是 Flashbots 主导开发的开源软件，验证者把它跑在共识客户端旁边，由它连接各个 Relay、拿报价、提交签名。上一篇里提到的 Flashbots 私人交易通道（MEV-Relay），现在就是这套体系的一部分。

据 [mevboost.pics](https://mevboost.pics) 统计，截至写作时，约 90% 的以太坊区块经由 MEV-Boost 出块。也就是说，绝大多数验证者接受了"我签字、别人排序"的分工。原因在钱：不跑 MEV-Boost 的验证者只能本地出块，拿不到这部分出价，下面的模拟里两者差了 26 倍。

把一场拍卖完整跑一遍。模拟的是：3 个 Builder 各自带着 bundle 组块出价，验证者还有一个兜底选项，不装 MEV-Boost、自己本地出块。看这 12 秒里的钱最后怎么分：

```python
"""
MEV-Boost 拍卖模拟：3 个 Builder 为同一个 slot 竞价
供应链分工：Searcher 捕猎 bundle -> Builder 组装区块并出价 -> Proposer 选最高价签名
"""

class Bundle:
    """Searcher 提交的原子包：要么全执行，要么全回滚——这是利润保障的关键"""
    def __init__(self, name, searcher, mev_value):
        self.name = name
        self.searcher = searcher    # 提交者
        self.mev_value = mev_value  # 这个 bundle 能提取的总价值（ETH）

class Searcher:
    """捕猎者：扫描 mempool / DEX 价差 / 清算机会，构造 bundle 卖给 Builder"""
    def __init__(self, name, keep_ratio):
        self.name = name
        self.keep_ratio = keep_ratio  # bundle 价值中自己留下的比例，其余让渡给 Builder
        self.profit = 0.0

class Builder:
    """打包商：收集 bundle 组装"利润最大的区块"，向 Proposer 报价"""
    def __init__(self, name, pass_ratio):
        self.name = name
        self.pass_ratio = pass_ratio  # 收入中拿去出价（返还给 Proposer）的比例
        self.bundles = []

    def build_and_bid(self, searchers):
        # 区块总 MEV = 所有 bundle 价值之和（真实世界还有 gas 小费，这里简化）
        total_mev = sum(b.mev_value for b in self.bundles)
        # 结算：Searcher 留下 keep_ratio，Builder 收到让渡的部分
        revenue = sum(b.mev_value * (1 - searchers[b.searcher].keep_ratio)
                      for b in self.bundles)
        # 出价 = 收入的大头返给 Proposer，自己只留零头
        bid = revenue * self.pass_ratio
        return total_mev, bid, revenue - bid

# ---- 参赛选手 ----
searchers = {
    "套利犬":   Searcher("套利犬", keep_ratio=0.12),    # 跨池搬砖的
    "清算猎手": Searcher("清算猎手", keep_ratio=0.15),  # 盯着借贷协议的
    "夹子之魂": Searcher("夹子之魂", keep_ratio=0.10),  # 就是上一篇那批人
}

builders = [
    Builder("Builder A", pass_ratio=0.90),
    Builder("Builder B", pass_ratio=0.92),
    Builder("Builder C", pass_ratio=0.88),
]

# 不同 Builder 吸引到不同的订单流（bundle 价值单位：ETH）
builders[0].bundles = [Bundle("b1", "套利犬", 0.150), Bundle("b2", "夹子之魂", 0.420),
                       Bundle("b3", "套利犬", 0.080)]
builders[1].bundles = [Bundle("b4", "清算猎手", 0.300), Bundle("b5", "套利犬", 0.210)]
builders[2].bundles = [Bundle("b6", "夹子之魂", 0.050), Bundle("b7", "清算猎手", 0.110),
                       Bundle("b8", "套利犬", 0.380), Bundle("b9", "套利犬", 0.020)]

print("=== 本 slot（12 秒）的 MEV-Boost 出块拍卖 ===\n")

bids = {}
for builder in builders:
    total_mev, bid, retained = builder.build_and_bid(searchers)
    bids[builder.name] = (bid, retained, total_mev)
    print(f"{builder.name}: 收到 {len(builder.bundles)} 个 bundle, "
          f"区块总 MEV {total_mev:.3f} ETH, 报价 {bid:.4f} ETH")

# Proposer 的兜底选项：不装 MEV-Boost，自己本地出块，只有 gas 小费可赚
LOCAL_TIP = 0.02
bids["本地出块(无 MEV-Boost)"] = (LOCAL_TIP, 0.0, LOCAL_TIP)
print(f"\n本地出块兜底: 只能赚 gas 小费 {LOCAL_TIP} ETH")

# Proposer 看谁报价高就签谁的头
winner = max(bids, key=lambda k: bids[k][0])
bid, retained, total_mev = bids[winner]
print(f"\n>>> Proposer 选了报价最高的: {winner} ({bid:.4f} ETH)，签名广播\n")

print("=== 中标区块的分账 ===")
print(f"Proposer 额外收入: {bid:.4f} ETH（是本地出块的 {bid / LOCAL_TIP:.0f} 倍）")
print(f"Builder 留存:      {retained:.4f} ETH")
print(f"区块总 MEV:        {total_mev:.3f} ETH")

# 只有中标 Builder 区块里的 bundle 会被真正执行，对应 Searcher 才落袋
winner_builder = next((b for b in builders if b.name == winner), None)
print("\n=== 本 slot Searcher 的猎物落袋 ===")
if winner_builder is None:
    print("Proposer 本地出块，Searcher 一无所获")
else:
    for bundle in winner_builder.bundles:
        s = searchers[bundle.searcher]
        s.profit += bundle.mev_value * s.keep_ratio
    for s in searchers.values():
        print(f"Searcher「{s.name}」: {s.profit:.4f} ETH")
```

代码说明：

整个模拟是三层分成：Searcher 把 bundle 价值的大头让给 Builder，换进区块的资格；Builder 把区块卖出最高价，出价的大头给 proposer；proposer 只管签名。几个关键参数：

- **Bundle**：Searcher 的原子包，`mev_value` 是这个包能提取的总 MEV。
- **Searcher**：`keep_ratio` 是它从 bundle 价值里自己留下的比例（现实里大约 10%~15%，竞争使然），剩下的让给 Builder，这是它换"入选区块"的方式。
- **Builder**：`pass_ratio` 是收入中拿去出价返给 proposer 的比例（现实里头部 Builder 普遍在 90% 上下），剩下的 `revenue - bid` 是 Builder 留存。
- **拍卖逻辑**：三个 Builder 各自组装、报价；proposer 还有一个兜底选项，不装 MEV-Boost、自己本地出块，但本地出块只能拿到 gas 小费。最后 `max` 一选，签名广播。
- **分账细节**：只有中标 Builder 区块里的 bundle 会被执行，所以只有它的 Searcher 真正拿到钱，这也是 Searcher 把同一个 bundle 同时投给多个 Builder 的原因。

运行结果：

```
=== 本 slot（12 秒）的 MEV-Boost 出块拍卖 ===

Builder A: 收到 3 个 bundle, 区块总 MEV 0.650 ETH, 报价 0.5224 ETH
Builder B: 收到 2 个 bundle, 区块总 MEV 0.510 ETH, 报价 0.4046 ETH
Builder C: 收到 4 个 bundle, 区块总 MEV 0.560 ETH, 报价 0.4316 ETH

本地出块兜底: 只能赚 gas 小费 0.02 ETH

>>> Proposer 选了报价最高的: Builder A (0.5224 ETH)，签名广播

=== 中标区块的分账 ===
Proposer 额外收入: 0.5224 ETH（是本地出块的 26 倍）
Builder 留存:      0.0580 ETH
区块总 MEV:        0.650 ETH

=== 本 slot Searcher 的猎物落袋 ===
Searcher「套利犬」: 0.0276 ETH
Searcher「清算猎手」: 0.0000 ETH
Searcher「夹子之魂」: 0.0420 ETH
```

结果里有三个数：

- proposer 收到 0.5224 ETH，是本地出块的 26 倍，所以 90% 的验证者都装 MEV-Boost；
- Builder A 留存 0.0580 ETH，约为区块总 MEV 的 9%；
- 没中标的清算 Searcher 一分钱没有，但也不亏本金，bundle 的原子性保证了这一点。

## 一张 40 美元的账单：跟着一笔被夹的交易走一遍

供应链讲的是谁干活、谁分钱，还差一个关键问题：钱是怎么从用户口袋里出来的。上一篇模拟过一次完整的"夹"，攻击者毛利 40.08 USDT，这里按"每个时刻池子里还剩多少币"的口径一笔一笔对上。

口径沿用上一篇：池子初始 1,000,000 USDT + 1,000 ETH，用户要买 10000 USDT 的 ETH，攻击者抢跑买 2000、等价格推高后卖出。四个时刻的池子状态：

| 时刻 | 池子（USDT / ETH） | ETH 价格 | 攻击者手里 |
| --- | --- | --- | --- |
| 抢跑前 | 1,000,000 / 1,000.00 | 1,000.00 | 0 |
| 抢跑 2000 成交后 | 1,002,000 / 998.00 | 1,004.00 | 1.996008 ETH（成本 2000）|
| 用户 10000 成交后 | 1,012,000 / 988.14 | 1,024.14 | 1.996008 ETH（市值 2044.20）|
| 反向卖出后 | 1,009,960 / 990.14 | 1,020.02 | 0（卖回得 2040.08 USDT）|

毛利 = 2040.08 − 2000 = 40.08 USDT。再看用户：没有攻击者插队，这 10000 USDT 能买到 9.900990 ETH；被夹之后实际到手 9.861700 ETH，少了 0.039291 ETH，按成交价折合约 40.2 USDT。这笔到手变少的损失叫滑点：下单时看到的价格和实际成交价之间的差，[《Web3 金融的基石 - Swap 和 Staking》](https://lucifer.ren/blog/2025/03/28/web3-swap-staking/ "Web3 金融的基石 - Swap 和 Staking")讲过它的来龙去脉。攻击者的毛利和用户的滑点损失对上了。

这 40 USDT 再顺着供应链分一遍，比例和上面的模拟一致（Searcher 留 12%，Builder 把剩余的 90% 出价给 Validator）：

| 分账 | 金额 |
| --- | --- |
| 用户的成交滑点损失 | ≈ 40.2 USDT |
| Searcher 留存（毛利 × 12%） | ≈ 4.81 USDT |
| Builder 留存（剩余 × 10%） | ≈ 3.53 USDT |
| Validator 收到的出价 | ≈ 31.74 USDT |

四行对上了。所以在 DEX 上成交后，到手的数量会比页面估价少一截，少的那部分没有消失，它沿着供应链往上走，最后变成某个验证者这个 slot 的出价收入。

## MEV 类型谱系

供应链讲完了，回头看 Searcher 找的都是什么机会。按对生态是否有害，MEV 大致分四类：

| 类型 | 玩法 | 对生态 | 说明 |
| ---- | ---- | ------ | ---------- |
| 套利 MEV | 发现同一个资产在两个池子价差，搬平它 | 中性偏健康 | 帮市场定价，赚的是价差 |
| 清算 MEV | 监控借贷协议的仓位健康度，抢先执行清算赚罚金 | 健康 | 清算罚金本来就是协议留给清算人的报酬 |
| 三明治 | 在用户交易前买入、之后卖出 | 有害 | 上一节那张 40 美元账单的主角，代码级拆解见[《Web3 的 Anti MEV：深入剖析“夹”与反制之道》](https://lucifer.ren/blog/2025/07/06/web3-mev/ "Web3 的 Anti MEV：深入剖析“夹”与反制之道") |
| backrun | 紧跟在某笔大交易之后执行 | 灰色地带 | 捡的是大交易造成的价格错位 |

清算 MEV 展开说一句。在[《探索 DeFi 借贷与收益率交易的无限潜力》](https://lucifer.ren/blog/2025/08/14/web3-defi/ "探索 DeFi 借贷与收益率交易的无限潜力")里讲过，借贷协议要求超额抵押，一旦抵押品价值跌破清算线，任何人都可以替协议触发清算、赚走一笔清算罚金。这套机制保证协议有偿付能力，Searcher 争抢清算机会，本身就在帮协议及时清算。清算时机取决于喂价，那是[《预言机：DeFi 里的价格到底是从哪来的？》](https://lucifer.ren/blog/2026/11/03/web3-oracle/ "预言机：DeFi 里的价格到底是从哪来的？")的内容。

## 总结

合并之后，MEV 从矿工独吞变成了供应链分账：

- **PoW → PoS 变了什么**：出块从算力竞争变成质押 32 ETH、每 12 秒随机抽一位 proposer，其他人投票；安全性从算力变成质押金加罚没。轮值的个人既没能力也没时间自己找 MEV，排序的活外包了出去；
- **供应链四角色**：Searcher 造 bundle，Builder 组区块出价，Relay 验区块、传报价，Validator 对最高出价签名。这套分工就是 PBS，把排序权从共识层剥离出去，共识层不用为了 MEV 变复杂、变集中；
- **MEV-Boost**：PBS 的事实实现，截至写作时约 90% 的区块经它出块，验证者每个 slot 的 MEV 收入是本地出块的几十倍，所以几乎没人不装；
- **类型谱系**：套利中性偏健康、清算是协议原生的生意、三明治有害、backrun 灰色；有害的是策略，不是供应链本身；

MEV 不会消失，只要排序权有价值，就有人抢。PBS 没有消灭 MEV，只是把它从矿工的暗箱里拿出来，放进了公开拍卖。blob 怎么把 L2 的转账降到几分钱，见[《blob：你的 L2 转账为什么只要几分钱》](https://lucifer.ren/blog/2026/11/14/web3-blob/ "blob：你的 L2 转账为什么只要几分钱")。

## 相关阅读

- [《Web3 的 Anti MEV：深入剖析“夹”与反制之道》](https://lucifer.ren/blog/2025/07/06/web3-mev/ "Web3 的 Anti MEV：深入剖析“夹”与反制之道")：本文的直接前置，三明治攻击的代码级拆解在那一篇
- [《blob：你的 L2 转账为什么只要几分钱》](https://lucifer.ren/blog/2026/11/14/web3-blob/ "blob：你的 L2 转账为什么只要几分钱")：同样用拍卖给稀缺资源定价
- [《探索 DeFi 借贷与收益率交易的无限潜力》](https://lucifer.ren/blog/2025/08/14/web3-defi/ "探索 DeFi 借贷与收益率交易的无限潜力")：清算 MEV 是 Searcher 的主要机会之一
- [《预言机：DeFi 里的价格到底是从哪来的？》](https://lucifer.ren/blog/2026/11/03/web3-oracle/ "预言机：DeFi 里的价格到底是从哪来的？")：清算时机取决于喂价

- [《从零开始构建区块链》](https://lucifer.ren/blog/2024/11/22/web3-zero-to-one/ "《从零开始构建区块链》")：PoS 在那篇只有一句话，本文展开
