---
title: 账户抽象：把 EOA 升级成智能合约账户
tags: [区块链, web3, Ethereum, 账户抽象]
categories:
  - [区块链]
date: 2026-11-11
---

先说一个很多人都遇到过的情况：钱包里躺着几百 USDC（一种和美元 1:1 锚定的链上代币），想转一点给朋友，界面却弹出"ETH 余额不足，无法支付 gas"。明明有钱，却连手续费都交不起。另一种情况更糟：抄助记词的那张纸丢了，没有"忘记密码"，没有客服，没有申诉入口，资产再也动不了。

这不怪钱包 App，怪以太坊账户模型。[《Web3 的入口 - 区块链钱包》](https://lucifer.ren/blog/2025/02/16/web3-wallet/ "Web3 的入口 - 区块链钱包")里介绍过的私钥账户叫 EOA（Externally Owned Account，外部账户），规则由协议写死。账户抽象（Account Abstraction，AA）要做的事就一件：把账户从"一把私钥"换成一段可编程的合约（智能合约：部署在链上、规则由代码写死、被调用时自动执行的程序），怎么验身份、怎么付 gas、怎么执行，全由代码说了算。

本文照例代码驱动：先用 Python 模拟 ERC-4337 里一个 UserOperation 从提交到结算的完整过程，再模拟社交恢复与 guardian 串通攻击，中间讲 EIP-7702。所有输出均为真实运行结果，纯标准库，复制即可跑。

<!-- more -->

## EOA 的三个限制

EOA 就是一把私钥对应一个地址，链上最常见的账户形态。它有三个限制：

私钥丢了，资产就动不了。 地址是由私钥推导出来的，换私钥等于换地址。所以私钥一丢，资产永久冻结；一被偷，立刻被转走。没有挂失，也没有改密码。

手续费只能用 ETH 付。 协议规定，手续费只能从交易发起者自己的 ETH 余额里扣，gas 的来龙去脉见[《Gas：链上一切行为的价格标签》](https://lucifer.ren/blog/2026/10/30/web3-gas/)。所以"一堆 USDC 加零 ETH"在链上什么都做不了，也没人能代付。

验证规则只有一条。 EOA 的验证逻辑就是签名对了放行。想加"每天最多转 100""只许转白名单地址"这类规则，没地方写。

三个限制的根源是同一个：EOA 的账户逻辑写死在协议里，改不了。智能合约的逻辑是代码，上面这些限制在里面都只是几行代码的事，这就是智能合约账户。两边对比如下：

![EOA 与智能合约账户对比：EOA 私钥丢了无法恢复、只能用 ETH 付 gas、规则单一，合约账户有恢复、限额、代付](https://lucifer.ren/blog/images/web3/aa-eoa-vs-contract.png)

## 合约账户能做什么

合约账户能做的事：

- **社交恢复**：私钥丢了，让几个你信任的人投票，换一把新的，资产原地不动，后文细讲。
- **批量调用**：approve 和 swap 一次签名、原子执行。approve 就是授权别人动你的币，swap 是把一种币换成另一种，两个动作打包成一笔，成则全成，败则全败。[《Web3 中的授权与撤销授权》](https://lucifer.ren/blog/2025/04/02/web3-approve/ "Web3 中的授权与撤销授权")里那笔单独的 approve 交易就不用发了。
- **gas 代付**：应用方替你垫 ETH，你用 USDC 结账，甚至完全免费，新用户不用先买 ETH。
- **消费限额 / 白名单**：单日限额、大额延迟到账、只许调用指定合约。私钥就算被钓鱼，损失也有上限。
- **session key**：给应用一把临时密钥，比如只能调用某个游戏合约、最多花 5 USDC、两小时后自动过期，不用每一步操作都签一次名。

怎么实现？先看 ERC-4337。

## ERC-4337：不改协议，在应用层实现

最直接的思路是改协议，让合约账户也能发起交易。这条路从 2017 年就有提案（以太坊创始人 Vitalik 的 EIP-86，后来的 EIP-2938 等，EIP 即以太坊改进提案的编号），但都没成：动共识层（全网节点共同遵守的底层规则）需要硬分叉（规则一改，所有节点必须同时升级，否则网络会裂成两条链），协调成本太高。

2021 年提出的 ERC-4337 换了个思路：协议一行不改，在应用层再造一套交易系统（ERC 是以太坊应用层标准的编号，4337 是这份标准的编号）。它不依赖任何硬分叉，靠部署一组合约实现，2023 年 3 月在主网生效。以太坊官方中文文档对"账户"的讲解看[这里](https://ethereum.org/zh/developers/docs/accounts/ "以太坊账户 - ethereum.org 官方中文文档")。

### 五个角色

用户提交的不是交易，而是 UserOperation，由 Bundler 打包成交易上链。一共五个角色：

- **UserOperation（UserOp）**：用户签名的操作请求，不是交易。sender 是账户合约的地址，callData 是要执行的调用，nonce 防重放，signature 是用户的签名。
- **Bundler**：从专用内存池 alt mempool（内存池是还没上链的交易排队等候的地方，这个是给 UserOp 专开的）收集一批 UserOp，打包进一笔真正的交易上链。gas 由它先垫付，它自己是个普通 EOA。
- **EntryPoint**：全局唯一的入口合约。逐个验签、查 nonce 防重放、确认付得起 gas，然后调度各个账户执行。
- **Account**：用户的合约账户。验证逻辑写在合约里（`validateUserOp` 函数），单签、多签、passkey（手机自带的指纹、刷脸登录凭证）、社交恢复都可以。
- **Paymaster**：可选角色，替用户出 gas，事后再向用户收 USDC。

### 一个 UserOp 从提交到结算

一个 UserOp 从提交到结算分五步：

1. 钱包构造 UserOp，用户签名，发进 alt mempool。它独立于普通交易池，带严格的准入规则（限制验证阶段能查哪些状态、能用哪些指令），防止有人用"模拟通过、上链必挂"的 UserOp 让 Bundler 白付 gas，也就是防 DoS（拒绝服务攻击：用海量垃圾请求把服务拖垮）。
2. Bundler 先在本地把每个 UserOp 模拟跑一遍，会失败的一律丢掉，剩下的打包成一笔交易，调用 `EntryPoint.handleOps`。
3. **EntryPoint 验证**：逐个调用账户的 `validateUserOp`（验签、检查 nonce 防重放、确认付得起 gas）。
4. **执行**：EntryPoint 逐个把 callData 交给账户合约执行，真正的转账、swap 在这一步发生。
5. **结算**：有 Paymaster 的调用它的 `postOp` 做事后结算（比如向你收 USDC）；EntryPoint 从账户或 Paymaster 的预存款里扣掉实际 gas 付给 Bundler，并发出事件。

两个细节：第一，Paymaster（以及多数账户）的 gas 钱是预存在 EntryPoint 合约里的，所以你的 ETH 余额可以一直是零；第二，一个 UserOp 验证失败，整笔 bundle（Bundler 打包的那一批）都会回滚，Bundler 白付 gas，所以它打包前必须先模拟。

![ERC-4337 的流程：用户提交 UserOp，Bundler 打包上链，EntryPoint 验证，Paymaster 代付 gas，账户合约执行](https://lucifer.ren/blog/images/web3/aa-userop-flow.png)

## 社交恢复：五个 guardian 里三个签名

社交恢复是合约账户最重要的能力。账户合约里除了 owner（你的签名密钥），还登记一组 guardian（守护人）和一个阈值，比如 3-of-5：私钥丢了，5 个 guardian 里有 3 个签名，就能换一个新的 owner。

关键设计是：guardian 只能帮你换 owner，动不了资产。转账只认 owner 的签名，guardian 的签名在转账时没有用。

恢复流程：私钥丢了，生成一把新密钥，请 guardian 对"把 owner 换成新地址"签名，凑够 3 个，合约进入宽限期（timelock），到期生效，旧密钥作废。全程资产不动、地址不变，变的只是谁有权签名。常见的实现还会给现任 owner 一个否决权。

guardian 怎么选？原则是分散、类型混合：亲友可能被社工，自己的另一台设备可能和手机一起丢，机构服务可能倒闭，各有各的失效方式，混着配才不会同时失效。

guardian 串通怎么办？guardian 想拿钱，必须先走换 owner 这条路，而这条路是公开的（链上可见）、慢的（有宽限期）、可否决的（现任 owner 能取消）；私钥被盗则是瞬间、无声、不可逆。但这不等于 guardian 串通无害：如果宽限期内没人发现，多数 guardian 确实能夺走账户，所以阈值、宽限期、异常提醒三样缺一不可。下面的代码会演示。

![社交恢复示意：5 个 guardian 中 3 个签名即可换新 owner，但 guardian 动不了资产](https://lucifer.ren/blog/images/web3/aa-social-recovery.png)

## EIP-7702：EOA 原地获得合约能力

4337 有一个问题：它的账户是一个新的合约地址。你用了五年的 EOA，上面的资产、授权、NFT 全得迁移到新地址，阻力很大。

EIP-7702 解决这个问题，2025 年 5 月随 Pectra 升级（以太坊一次计划内的全网升级）上线主网。它新增了一种交易类型（`0x04`），交易里带一个授权列表：EOA 的主人用私钥签一条授权，"把我的账户代码指向合约 X"。授权生效后，EOA 的代码位置会被写入一个委托标记：`0xef0100 || 合约地址`（共 23 字节）。此后任何人调用这个 EOA，跑的都是合约 X 的代码，但读写的是 EOA 自己的存储和余额。

再强调一遍我在 approve 那篇里特别指出的事实：委托是长期的，不是只在一笔交易内有效。"交易期间临时获得合约能力、用完自动恢复"这种流传甚广的说法，与最终上线的行为不符。委托在交易结束后持久存在，会一直挂在账户上，直到你再签一笔 7702 授权把它改掉或清空（把委托指向零地址，一个没有私钥、谁也控制不了的占位地址）。所以签 7702 授权等于把账户的执行逻辑长期交给那个合约，委托给恶意合约就等于把账户交出去，钱包对这类签名必须给出醒目提示。

还有个容易被忽略的事实：原私钥依然有效，而且权限最高，它随时可以改掉委托、发普通交易。所以 7702 给了你批量调用、gas 代付、限额这些功能，但解决不了私钥单点的问题：私钥被偷，小偷照样能把委托改掉。要解决这个，还是得用带社交恢复的合约账户。

7702 与 4337 不是竞争关系：委托指向的合约完全可以是一个兼容 4337 的账户实现，这样老 EOA 也能用 4337 的流程和 Paymaster。

## 4337 vs 7702：一张表看懂怎么选

怎么选：

| 维度 | ERC-4337 | EIP-7702 |
| --- | --- | --- |
| 账户形态 | 独立的合约账户 | EOA 上挂一个委托标记 |
| 要不要换地址 | 要，新账户是新合约地址 | 不要，原地址原地升级 |
| 初始成本 | 要部署账户合约（可以由"账户工厂"合约代劳，推迟到第一笔 UserOp） | 一笔带授权的交易，委托到已部署的合约，无需部署 |
| 私钥单点 | 可消除：owner 可换，旧密钥作废 | 解决不了：原私钥始终是最高权限 |
| 与现有钱包生态兼容性 | 合约地址，部分 DApp 需适配（如签名验证走 ERC-1271 合约验签标准） | 最好：地址、资产、历史授权全部保留 |
| 适合场景 | 新用户、应用内嵌钱包、需要社交恢复与多因子 | 存量 EOA 想要批量调用、代付、限额 |

新账户直接用 4337 合约账户，老账户想加功能用 7702。

## AA 与 MPC：解决的不是同一个问题

讲到"解决私钥单点"，你可能会想起[《更加安全的区块链钱包：MPC 钱包》](https://lucifer.ren/blog/2025/03/05/web3-mpc/ "更加安全的区块链钱包：MPC 钱包")。MPC 和 AA 常被放在一起比，其实根本不在一个维度：

- **MPC 是密码学手段**：把私钥拆成三片，三方各藏一片，签名时三方各算各的，凑出一个完整签名，完整私钥从头到尾没出现过。但账户规则没变：链上看到的仍是一个普通 EOA 的普通签名，不能批量、不能代付、不能限额。
- **AA 是账户规则升级**：密钥还是那一把（或者几把），但规则写在合约里，由链上强制执行。

所以二者解决的是不同层的问题：MPC 管私钥怎么保管，AA 管账户规则怎么定，可以叠加：用 MPC 保管合约账户的 owner 密钥，私钥这一层没有单点，账户这一层还有限额和恢复。顺带一提，MPC 那篇里讲的多签钱包，其实就是一种智能合约账户。

## Python 模拟

> 下面两段是完整的可运行模拟，每一步和数字都对着链上真实流程。结论：四个用户的 UserOp 由 Bundler 打包，Paymaster 代付，三个人一分钱 ETH 都没花就完成了操作。

两段都只用标准库。为了不引第三方依赖，签名用"私钥拼消息再哈希"来模拟（真实链上是 ECDSA 验签，一种基于椭圆曲线密码学的签名算法；链上从不保存私钥，代码里的 `PRIVATE_KEYS` 字典纯属模拟）。第一段模拟 UserOperation 的完整流程，第二段模拟社交恢复与 guardian 串通攻击。

### 模拟一：一个 UserOp 的完整流程

Alice、Bob、Carol 各有 1000 USDC、0 ETH，在 EOA 下这三个人谁都动不了账。现在每人都部署了自己的账户合约：Alice 和 Carol 想转账，请 Paymaster 代付 gas；Bob 想 approve + swap 批量执行，用自己的预存款付 gas；另外还有个 Mallory 伪造 Alice 的签名，想混进去一个 UserOp。

```python
# ERC-4337 UserOperation 生命周期模拟（纯标准库）：UserOp -> alt mempool -> bundler
# 预检打包 -> EntryPoint 验签/执行/结算 -> 事件回执
import hashlib
import json

PRIVATE_KEYS = {}   # 地址 -> 私钥（真实链上不存私钥，这里只为本地验签能跑）
NAMES = {}          # 地址 -> 昵称
USDC_BALANCE = {}   # 地址 -> USDC 余额
ETH_BALANCE = {}    # 地址 -> ETH 余额（见证奇迹：用户全程为 0）
ALT_MEMPOOL = []    # 另类内存池：只收严格格式的 UserOp，与普通交易池隔离（防 DoS）

def sign(pk, msg):  # 模拟 ECDSA：私钥 + 消息 -> 签名（真实世界是椭圆曲线，这里用哈希代替）
    return hashlib.sha256(f"{pk}|{msg}".encode()).hexdigest()

def new_account(name):  # 注册新身份：生成私钥与地址
    pk = hashlib.sha256(f"seed:{name}".encode()).hexdigest()
    addr = "0x" + hashlib.sha256(f"addr:{name}".encode()).hexdigest()[:40]
    PRIVATE_KEYS[addr], NAMES[addr] = pk, name
    return addr

def label(a):   return NAMES.get(a, a[:10])
def usdc_of(a): return USDC_BALANCE.get(a, 0.0)

def post_op(paymaster, user, fee=0.5):  # Paymaster 的 postOp：垫付后向用户收 0.5 USDC 服务费
    USDC_BALANCE[user] = usdc_of(user) - fee
    USDC_BALANCE[paymaster] = usdc_of(paymaster) + fee
    return fee

class UserOp:  # 仿交易的"意图对象"：描述想做什么 + 如何证明"我是本人"
    def __init__(self, sender, call_data, nonce, paymaster=None):
        self.sender = sender          # 账户合约地址，不再是裸 EOA
        self.call_data = call_data    # 想执行的调用列表
        self.nonce = nonce            # 防重放序号
        self.paymaster = paymaster    # 可选：代付 gas 的 Paymaster
        self.signature = None         # owner 对整个 UserOp 的签名

    def canonical(self):  # 规范序列化：签名与验签必须基于完全相同的字节
        return json.dumps([self.sender, self.call_data, self.nonce, self.paymaster],
                          ensure_ascii=False)

    def sign_with(self, owner):
        self.signature = sign(PRIVATE_KEYS[owner], self.canonical())
        return self

class Account:  # 每个用户自己的账户合约：地址即账户，owner 是唯一的日常钥匙
    def __init__(self, owner):
        self.owner = owner
        self.addr = "0x" + hashlib.sha256(f"acct:{owner}".encode()).hexdigest()[:40]
        NAMES[self.addr] = f"{label(owner)}的账户合约"

    def validate_user_op(self, op, expected_nonce):  # EntryPoint 回调：合约自己验签
        if op.sender != self.addr or op.nonce != expected_nonce:
            return False
        return sign(PRIVATE_KEYS[self.owner], op.canonical()) == op.signature

def execute(acct, call):  # 迷你 EVM：只认三种调用（真实实现是合约代码在 EVM 里执行）
    if call[0] == "usdc_transfer":
        _, to, amt = call
        assert usdc_of(acct.owner) >= amt, "USDC 余额不足"
        USDC_BALANCE[acct.owner] -= amt
        USDC_BALANCE[to] = usdc_of(to) + amt
        return f"转 {amt} USDC 给 {label(to)}"
    if call[0] == "approve":
        return f"授权 {label(call[1])} 可动用 {call[2]} USDC"
    if call[0] == "swap":
        return f"在 DEX {call[1]}"
    raise ValueError(f"未知调用 {call[0]}")

def entry_point_handle_ops(bundle, accounts, bundler_addr, deposits, nonces):  # 全局唯一入口合约
    events, gas_price = [], 2e-9  # 2 gwei，简化处理
    print(f"\n>>> EntryPoint.handleOps() 收到 bundle：{len(bundle)} 个 UserOp")
    for idx, op in enumerate(bundle, 1):
        acct = accounts[op.sender]
        gas = 21000 + len(op.canonical().encode()) * 50   # 简化的 gas 模型
        cost = gas * gas_price
        expected = nonces.get(op.sender, 0)
        if not acct.validate_user_op(op, expected):       # 第 1 步：验签 + 防重放
            raise RuntimeError(f"FailedOp(#{idx})：验证失败，整笔 bundle 回滚，Bundler 白付 gas")
        print(f"  #{idx} [1] validateUserOp 通过：{label(op.sender)} 签名有效，nonce={expected}")
        results = [execute(acct, c) for c in op.call_data]  # 第 2 步：执行意图
        nonces[op.sender] = expected + 1                  # 成功后才递增 nonce
        print(f"  #{idx} [2] 执行：{'；'.join(results)}")
        # 第 3 步：gas 结算。有 Paymaster 用 Paymaster，否则扣账户自己的预存款
        payer = op.paymaster or op.sender
        deposits[payer] = deposits.get(payer, 0.0) - cost
        # EntryPoint 把实际消耗补偿给 Bundler（它垫付了整笔 bundle 交易的手续费）
        deposits[bundler_addr] = deposits.get(bundler_addr, 0.0) + cost
        extra = ""
        if op.paymaster:
            extra = f"；postOp 向用户收 {post_op(op.paymaster, acct.owner)} USDC 服务费"
        print(f"  #{idx} [3] gas={gas}（{cost:.9f} ETH）由 {label(payer)} 支付{extra}")
        events.append(f"UserOperationEvent(sender={label(op.sender)}, success=True, "
                      f"gas 付款方={label(payer)}, 实际费用={cost:.9f} ETH)")
    print("\n--- 本 bundle 产生的事件回执 ---")
    for e in events:
        print("   " + e)

def bundler_pack(limit, accounts):  # 打包者预检：真实 Bundler 会先本地模拟，防赔本防 DoS
    cands, ALT_MEMPOOL[:] = ALT_MEMPOOL[:limit], ALT_MEMPOOL[limit:]
    picked, dropped = [], []
    for op in cands:
        ok = sign(PRIVATE_KEYS[accounts[op.sender].owner], op.canonical()) == op.signature
        (picked if ok else dropped).append(op)
    print(f"[bundler] Bundler-01 预检 alt mempool 中的 {len(cands)} 个 UserOp：")
    for op in picked:
        print(f"   [通过] {label(op.sender)}：{op.call_data[0][0]} 等调用")
    for op in dropped:
        print(f"   [丢弃] {label(op.sender)}：签名预检失败，赔本买卖不做")
    print(f"[bundler] 将 {len(picked)} 个 UserOp 打包成一笔 bundle 交易（calldata = handleOps）")
    return picked

def main():
    alice, bob, carol = new_account("Alice"), new_account("Bob"), new_account("Carol")
    dex, bundler = new_account("UniswapV2Router"), new_account("Bundler-01")
    for u in (alice, bob, carol):   # 三个用户全是 USDC，ETH 余额为 0（EOA 时代的经典窘境）
        USDC_BALANCE[u] = 1000.0
    a, b, c = Account(alice), Account(bob), Account(carol)  # 每人部署一个自己的账户合约
    accounts = {x.addr: x for x in (a, b, c)}
    pm = "0x" + hashlib.sha256(b"pm:GaslessSwapPaymaster").hexdigest()[:40]; NAMES[pm] = "GaslessSwapPaymaster"
    deposits = {pm: 0.05, b.addr: 0.01}   # gas 专款预存在 EntryPoint：Paymaster 一份，Bob 自付一份
    ops = [
        UserOp(a.addr, [("usdc_transfer", bob, 30)], 0, pm).sign_with(alice),
        UserOp(b.addr, [("approve", dex, 500), ("swap", "用 100 USDC 换 ETH")], 0).sign_with(bob),
        UserOp(c.addr, [("usdc_transfer", alice, 10)], 0, pm).sign_with(carol),
    ]
    op_evil = UserOp(a.addr, [("usdc_transfer", new_account("Mallory"), 999)], 1)
    op_evil.signature = "0x" + "66" * 32   # Mallory 伪造的签名
    ALT_MEMPOOL.extend(ops + [op_evil])    # 用户把签好的 UserOp 扔进 alt mempool

    entry_point_handle_ops(bundler_pack(4, accounts), accounts, bundler, deposits, {})
    print("\n--- 结账时刻：费用流全景 ---")
    for u in (alice, bob, carol):
        print(f"   {label(u)}：ETH={ETH_BALANCE.get(u, 0.0):.9f}，USDC={usdc_of(u):.2f}")
    print(f"   Paymaster 结余：EntryPoint 预存 {deposits[pm]:.9f} ETH，收到服务费 {usdc_of(pm):.2f} USDC")
    print(f"   Bob 的账户合约 gas 预存结余：{deposits[b.addr]:.9f} ETH")
    print(f"   Bundler-01 垫付获补偿：{deposits[bundler]:.9f} ETH")

main()
```

运行结果：

```
[bundler] Bundler-01 预检 alt mempool 中的 4 个 UserOp：
   [通过] Alice的账户合约：usdc_transfer 等调用
   [通过] Bob的账户合约：approve 等调用
   [通过] Carol的账户合约：usdc_transfer 等调用
   [丢弃] Alice的账户合约：签名预检失败，赔本买卖不做
[bundler] 将 3 个 UserOp 打包成一笔 bundle 交易（calldata = handleOps）

>>> EntryPoint.handleOps() 收到 bundle：3 个 UserOp
  #1 [1] validateUserOp 通过：Alice的账户合约 签名有效，nonce=0
  #1 [2] 执行：转 30 USDC 给 Bob
  #1 [3] gas=29300（0.000058600 ETH）由 GaslessSwapPaymaster 支付；postOp 向用户收 0.5 USDC 服务费
  #2 [1] validateUserOp 通过：Bob的账户合约 签名有效，nonce=0
  #2 [2] 执行：授权 UniswapV2Router 可动用 500 USDC；在 DEX 用 100 USDC 换 ETH
  #2 [3] gas=28750（0.000057500 ETH）由 Bob的账户合约 支付
  #3 [1] validateUserOp 通过：Carol的账户合约 签名有效，nonce=0
  #3 [2] 执行：转 10 USDC 给 Alice
  #3 [3] gas=29300（0.000058600 ETH）由 GaslessSwapPaymaster 支付；postOp 向用户收 0.5 USDC 服务费

--- 本 bundle 产生的事件回执 ---
   UserOperationEvent(sender=Alice的账户合约, success=True, gas 付款方=GaslessSwapPaymaster, 实际费用=0.000058600 ETH)
   UserOperationEvent(sender=Bob的账户合约, success=True, gas 付款方=Bob的账户合约, 实际费用=0.000057500 ETH)
   UserOperationEvent(sender=Carol的账户合约, success=True, gas 付款方=GaslessSwapPaymaster, 实际费用=0.000058600 ETH)

--- 结账时刻：费用流全景 ---
   Alice：ETH=0.000000000，USDC=979.50
   Bob：ETH=0.000000000，USDC=1030.00
   Carol：ETH=0.000000000，USDC=989.50
   Paymaster 结余：EntryPoint 预存 0.049882800 ETH，收到服务费 1.00 USDC
   Bob 的账户合约 gas 预存结余：0.009942500 ETH
   Bundler-01 垫付获补偿：0.000174700 ETH
```

几个看点：

- 4 个 UserOp 进入 alt mempool，Bundler 预检时把伪造签名的那一个丢了。
- **gas 对得上账**：Paymaster 垫付 2 × 0.0000586 ETH，Bob 自付 0.0000575 ETH，合计 0.0001747 ETH，正好是 Bundler 收到的钱；Paymaster 另收了 1 USDC。
- **简化说明**：gas 模型和 0.5 USDC 费率是随手定的；迷你 EVM（EVM 是以太坊虚拟机，所有合约代码的执行引擎，这里只搭了个认得几种调用的玩具版）里的 approve 和 swap 只返回描述、不真动余额（所以 Bob 的 USDC 没少 100）；真实的 EntryPoint 是两个循环，先跑完所有 UserOp 的验证、再统一执行，这里为了好读合成了一个循环。

### 模拟二：社交恢复与 guardian 串通

Alice 的账户有 5 个 guardian（闺蜜、弟弟、旧手机备份、两家机构），阈值 3/5，宽限期 3 天。三个场景：日常转账；私钥丢了走恢复流程；Mallory 串通 3 个 guardian 发起攻击，看"guardian 只能换 owner、动不了资产"这条设计扛不扛得住。

```python
# 社交恢复模拟（纯标准库）
# 5 个 guardian、3 签通过 -> 换新 owner；恶意 guardian 串通也只能换 owner，不能直接搬资产
import hashlib

PRIVATE_KEYS = {}   # 地址 -> 私钥（模拟用，真实链上不存）
NAMES = {}          # 地址 -> 昵称

def sign(pk, msg):  # 模拟 ECDSA 签名
    return hashlib.sha256(f"{pk}|{msg}".encode()).hexdigest()

def new_account(name):
    pk = hashlib.sha256(f"seed:{name}".encode()).hexdigest()
    addr = "0x" + hashlib.sha256(f"addr:{name}".encode()).hexdigest()[:40]
    PRIVATE_KEYS[addr], NAMES[addr] = pk, name
    return addr

def label(a): return NAMES.get(a, a[:10])
def sig_by(who, msg): return sign(PRIVATE_KEYS[who], msg)   # 用某人的钥匙对消息签名

class VaultAccount:
    """带社交恢复的智能合约账户。权限设计（关键）：
    - execute_transfer()：只认"当前 owner"的签名 —— 资产动用权
    - request_recovery()：凑够阈值个 guardian 签名 —— 只能换 owner，碰不到资产
    - cancel_recovery()：owner 可一票否决进行中的恢复 —— 防恶意 guardian 偷换"""
    def __init__(self, owner, guardians, threshold=3, delay=3):
        self.owner, self.guardians, self.threshold = owner, list(guardians), threshold
        self.delay = delay        # 恢复宽限期（天）：换 owner 不是瞬间生效
        self.usdc = 1000.0        # 资产挂在账户合约名下，不挂在任何私钥名下
        self.sent = {}            # 转出记录：收款地址 -> 累计金额
        self.recovery_nonce = 0   # 防重放：每次恢复流程序号递增
        self.pending = None       # 进行中的恢复：(new_owner, 剩余宽限天数)

    def execute_transfer(self, signature, message, amount, to):  # 转账：只认当前 owner 的签名
        if signature != sign(PRIVATE_KEYS[self.owner], message):
            return f"[拒绝] 签名不是当前 owner（{label(self.owner)}）出的，转账被拒"
        self.usdc -= amount
        self.sent[to] = self.sent.get(to, 0.0) + amount
        return f"[成功] 转 {amount:.0f} USDC 给 {label(to)}，账户余额 {self.usdc:.0f} USDC"

    def recovery_message(self, new_owner):
        return f"RECOVERY|nonce={self.recovery_nonce}|new_owner={new_owner}"

    def request_recovery(self, new_owner, votes):  # guardians 投票：凑够阈值才进入宽限期
        msg = self.recovery_message(new_owner)
        valid = {g for (g, sig) in votes
                 if g in self.guardians and sign(PRIVATE_KEYS[g], msg) == sig}
        if len(valid) < self.threshold:
            return f"[拒绝] 有效 guardian 签名 {len(valid)}/{self.threshold}，恢复请求不生效"
        self.pending = (new_owner, self.delay)
        return f"[受理] {len(valid)} 名 guardian 投票通过，换 owner 进入 {self.delay} 天宽限期（链上公开可查）"

    def tick(self, days=1):  # 时间流逝：宽限期倒计时
        if not self.pending:
            return "[无事发生] 当前没有进行中的恢复"
        new_owner, remaining = self.pending[0], self.pending[1] - days
        if remaining > 0:
            self.pending = (new_owner, remaining)
            return f"[等待] 宽限期还剩 {remaining} 天"
        old, self.owner, self.pending = self.owner, new_owner, None
        self.recovery_nonce += 1
        return f"[生效] owner 已从 {label(old)} 换为 {label(new_owner)}，旧钥匙从此作废"

    def cancel_recovery(self, signature, message):  # owner 一票否决进行中的恢复
        if signature == sign(PRIVATE_KEYS[self.owner], message):
            self.pending = None
            return "[成功] 当前 owner 否决了这次恢复，恶意换钥匙失败"
        return "[拒绝] 只有当前 owner 能取消恢复"

alice, alice_new, mallory = new_account("Alice"), new_account("Alice-新手机"), new_account("Mallory")
# guardian 阵容：亲友 + 设备 + 机构混合
g1, g2, g3 = new_account("闺蜜小王"), new_account("弟弟"), new_account("旧手机备份")
g4, g5 = new_account("钱包服务商恢复服务"), new_account("机构托管商B")
vault = VaultAccount(alice, [g1, g2, g3, g4, g5], threshold=3, delay=3)
print(f"账户部署完成：owner = {label(vault.owner)}，资产 = {vault.usdc:.0f} USDC（挂在账户合约名下）")
print(f"   guardians = {[label(g) for g in vault.guardians]}（阈值 3/5，宽限期 3 天）")

print("\n[场景1] Alice 日常转账：")
msg1 = f"transfer 100 USDC to {label(g2)}"
print("   " + vault.execute_transfer(sig_by(alice, msg1), msg1, 100, g2))

print("\n[场景2] Alice 存私钥的手机摔坏了，钥匙没了（但她人还在）")
msg_r = vault.recovery_message(alice_new)
votes = [(g, sig_by(g, msg_r)) for g in (g1, g2, g4)]   # 闺蜜 + 弟弟 + 机构
print("   发起恢复：" + vault.request_recovery(alice_new, votes))
print("   第 1 天：" + vault.tick())
print("   第 2~3 天：" + vault.tick(2))
msg_old = f"transfer 900 USDC to {label(mallory)}"
print("   旧钥匙垂死挣扎：" + vault.execute_transfer(sig_by(alice, msg_old), msg_old, 900, mallory))
msg2 = f"transfer 50 USDC to {label(g1)}"
print("   新钥匙接管转账：" + vault.execute_transfer(sig_by(alice_new, msg2), msg2, 50, g1))

print("\n[场景3] 攻击视角：Mallory 串通了 3 个 guardian（弟弟/旧手机/机构B）")
gang = (g2, g3, g5)
msg_evil = f"transfer 900 USDC to {label(mallory)}"
tries = [vault.execute_transfer(sig_by(g, msg_evil), msg_evil, 900, mallory) for g in gang]
print(f"   3 人各签一次直冲转账入口：{sum(t.startswith('[拒绝]') for t in tries)}/3 被拒")
print("   拒绝原因：" + tries[0])
msg_bad = vault.recovery_message(mallory)
print("   改走合法路径换 owner：" + vault.request_recovery(mallory, [(g, sig_by(g, msg_bad)) for g in gang]))
print("   第 1 天：" + vault.tick())
cancel_msg = f"CANCEL|nonce={vault.recovery_nonce}"
print("   Alice 发现这笔不是自己发起的恢复，一票否决：" +
      vault.cancel_recovery(sig_by(vault.owner, cancel_msg), cancel_msg))
print("   第 2 天：" + vault.tick())
print(f"\n[结局] 账户余额 {vault.usdc:.0f} USDC，Mallory 到手 {vault.sent.get(mallory, 0.0):.0f} USDC；"
      f"当前 owner：{label(vault.owner)}")
```

运行结果：

```
账户部署完成：owner = Alice，资产 = 1000 USDC（挂在账户合约名下）
   guardians = ['闺蜜小王', '弟弟', '旧手机备份', '钱包服务商恢复服务', '机构托管商B']（阈值 3/5，宽限期 3 天）

[场景1] Alice 日常转账：
   [成功] 转 100 USDC 给 弟弟，账户余额 900 USDC

[场景2] Alice 存私钥的手机摔坏了，钥匙没了（但她人还在）
   发起恢复：[受理] 3 名 guardian 投票通过，换 owner 进入 3 天宽限期（链上公开可查）
   第 1 天：[等待] 宽限期还剩 2 天
   第 2~3 天：[生效] owner 已从 Alice 换为 Alice-新手机，旧钥匙从此作废
   旧钥匙垂死挣扎：[拒绝] 签名不是当前 owner（Alice-新手机）出的，转账被拒
   新钥匙接管转账：[成功] 转 50 USDC 给 闺蜜小王，账户余额 850 USDC

[场景3] 攻击视角：Mallory 串通了 3 个 guardian（弟弟/旧手机/机构B）
   3 人各签一次直冲转账入口：3/3 被拒
   拒绝原因：[拒绝] 签名不是当前 owner（Alice-新手机）出的，转账被拒
   改走合法路径换 owner：[受理] 3 名 guardian 投票通过，换 owner 进入 3 天宽限期（链上公开可查）
   第 1 天：[等待] 宽限期还剩 2 天
   Alice 发现这笔不是自己发起的恢复，一票否决：[成功] 当前 owner 否决了这次恢复，恶意换钥匙失败
   第 2 天：[无事发生] 当前没有进行中的恢复

[结局] 账户余额 850 USDC，Mallory 到手 0 USDC；当前 owner：Alice-新手机
```

三个场景对应三个结论：

- **场景 2**：3 个 guardian 签名，把 owner 换成新密钥，宽限期过后生效，旧密钥随即作废。丢私钥从资产永久冻结变成走一遍恢复流程。
- **场景 3 前半**：3 个串通的 guardian 各签一次想直接转走 900 USDC，3/3 全被拒。guardian 的签名只对换 owner 有效，转账不看它。
- **场景 3 后半**：他们只能改走换 owner 这条路，而这会进入 3 天公开宽限期，现任 owner 一票否决，攻击失败。
- 但社交恢复依赖 guardian 本身可靠，它解决不了 guardian 串通，只能让串通变得公开、可否决。

## 总结

- 账户抽象 = 把账户的验证、付费、执行逻辑从协议层挪到合约层；
- ERC-4337 不改协议，在应用层实现：用户提交 UserOperation，Bundler 打包上链，EntryPoint 验签，Paymaster 代付 gas，账户合约执行，2023 年 3 月上线主网；
- EIP-7702 随 2025 年 5 月的 Pectra 上线：签一条授权，把账户代码委托给一个合约（`0xef0100 || 地址` 的持久委托标记），原地址直接获得合约能力；委托是长期的，但原私钥仍是最高权限，私钥单点没有解决；
- **社交恢复是 AA 最重要的应用**：guardian 只能换 owner、动不了资产，配合宽限期和否决权，把单点故障变成多人治理；
- **MPC 与 AA 互不冲突**：一个管私钥怎么保管（拆成三片），一个管账户规则，可以组合使用。


## 相关阅读

- [《Web3 中的授权与撤销授权》](https://lucifer.ren/blog/2025/04/02/web3-approve/ "Web3 中的授权与撤销授权")：EIP-7702 在那篇只讲了授权切片，本文是全景
- [《Web3 的入口 - 区块链钱包》](https://lucifer.ren/blog/2025/02/16/web3-wallet/ "Web3 的入口 - 区块链钱包")：EOA 与钱包的关系
- [《更加安全的区块链钱包：MPC 钱包》](https://lucifer.ren/blog/2025/03/05/web3-mpc/ "更加安全的区块链钱包：MPC 钱包")：密钥拆分路线 vs 账户升级路线
- [《Gas：链上一切行为的价格标签》](https://lucifer.ren/blog/2026/10/30/web3-gas/)：理解 paymaster 代付的前提是懂 gas
- [《从零开始构建区块链》](https://lucifer.ren/blog/2024/11/22/web3-zero-to-one/ "《从零开始构建区块链》")：EOA/合约账户的底层是交易与合约调用
