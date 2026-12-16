---
title: 合约安全审计入门：读不懂 Solidity，也能看懂审计报告
tags: [区块链, web3, 安全, 审计]
categories:
  - [区块链]
date: 2026-11-10
---

[《我是一个区块链黑客（第一篇）》](https://lucifer.ren/blog/2025/03/01/web3-hacker-1/ "我是一个区块链黑客（第一篇）")结尾的防范清单，最后一条写着"定期审计合约代码"，一句话打发了价值几十万美元的行业服务。聊 DeFi 保险的[《DeFi 保险：谁来保护你的链上资产？》](https://lucifer.ren/blog/2026/04/22/web3-defi-insurance/ "DeFi 保险：谁来保护你的链上资产？")则把"审计次数"列进了协议风险评分表。

审计到底是什么？谁在审？报告怎么读？普通人能不能自己跑两下？本文回答这四个问题。

先说结论：审计不是保险单。Euler Finance 审过不止一轮，2023 年 3 月还是被闪电贷攻击卷走 1.97 亿美元（闪电贷是链上"借币、用完即还、无需抵押"的一笔交易内借贷；后来黑客退还了大部分）。原因不复杂：审计是时间盒（time-boxed）内的抽检，不是数学证明。几个工程师花一两周，对着几万行代码找毛病，找到的是他们能找到的，不是全部。

读不懂 Solidity（写智能合约用的编程语言）没关系，审计报告本来就不全是写给程序员的，普通用户才是最该会读它的人。看得懂代码更好，文末有个一百来行的玩具扫描器可以自己跑。

<!-- more -->

## 一、审计不是保险单，是什么？

审计的定义：在有限时间内，用工具加人力，对特定版本的合约代码做一次系统性检查。三个限定词一个都不能丢：

- "有限时间"（一到四周）：几个工程师查一两周，查到的是这段时间里能找到的；
- "特定版本"（审的是哪个 commit 就是哪个 commit；commit 是程序员行话，指代码的某次版本快照）：审计之后代码改了，报告就管不着了；
- "系统性检查"（覆盖已知模式，但不承诺穷尽）：已知类型的漏洞会逐类查，没人见过的漏洞类型不保证。

两个审计过之后照样出事的著名案例：

- **Euler Finance（2023 年 3 月，1.97 亿美元）**：这个借贷协议审过不止一轮（还办过审计竞赛），但出问题的 `donateToReserves` 函数是最后一轮审计之后新加的，缺了偿付能力检查。审计的是 A 版本，上线的是 B 版本，审计结论不跟着新代码走。
- **Wormhole（2022 年 2 月，约 3.26 亿美元）**：这个跨链桥的 Solana 侧合约被安全公司 Neodyme 审过，漏洞出在补丁提交到了 GitHub、线上程序没更新。代码修了、部署没跟上，等于没修，攻击者伪造守护人签名搬走了约 3.26 亿美元。同一个协议后来通过漏洞赏金平台 Immunefi 给一位白帽（找出漏洞、上报换赏金的黑客，第七节细说）付了 1000 万美元赏金，当年创下纪录。

还有一点：审计审的是合约代码，管不了合约之外的世界。[《我是一个区块链黑客（第一篇）》](https://lucifer.ren/blog/2025/03/01/web3-hacker-1/ "我是一个区块链黑客（第一篇）")开头聊的 Bybit 事件，14.6 亿美元的损失，Safe 的合约本身没有任何漏洞，问题出在某位开发者的电脑被入侵。审计管不到团队成员的电脑，也管不到前端和运维。

所以对审计的正确预期是降低风险，不是消灭风险。它和锁门、监控、保险一起构成防御纵深，单独拎出来谁都不是护身符。

## 二、漏洞都长什么样：六大类

审计公司在找什么？绝大多数被利用的漏洞逃不出这六类：

1. **重入攻击**：外部转账先于状态更新。余额还没扣，钱已经递出去了，调用者借着转账的机会又调了一次合约，再取一次。历史第一名就是 The DAO 事件（2016 年，约 360 万枚 ETH），[《我是一个区块链黑客（第一篇）》](https://lucifer.ren/blog/2025/03/01/web3-hacker-1/ "我是一个区块链黑客（第一篇）")用整段代码拆解过。
2. **权限控制缺失**：该设权限的函数没设，或者用 `tx.origin` 做鉴权（校验操作者身份），钓鱼合约能冒充最初的交易发起人通过校验。反过来，`onlyOwner` 滥用是另一个极端：所有关键函数只有管理员一个人能调，他想干什么干什么，去中心化名存实亡（授权模型的细节见[《Web3 中的授权与撤销授权》](https://lucifer.ren/blog/2025/04/02/web3-approve/ "Web3 中的授权与撤销授权")）。
3. **预言机操纵**：合约自身逻辑没错，但喂给它的价格可以被人操纵。抵押品被高估，然后凭空贷出真钱，这是当代 DeFi 被黑的第一大类（详见[《预言机：DeFi 里的价格到底是从哪来的？》](https://lucifer.ren/blog/2026/11/03/web3-oracle/)）。
4. **整数溢出**：数大到超出上限后绕回从头算的老问题。Solidity 0.8 起编译器（把人写的代码翻译成链上可执行程序的工具）内置了溢出检查，新合约基本免疫，但链上还跑着大量 0.8 之前部署的老合约。2018 年 BEC 代币因为一个整数溢出，把余额直接刷成了天文数字，项目几乎当场归零。
5. **逻辑与经济模型漏洞**：最难查的一类。每一行代码单独看都对，但规则组合起来能被人利用。2022 年 10 月，Solana 上的 Mango Markets 被人用互相挂单的方式，在低流动性的 MNGO 永续市场里把价格拉到远高于市场的位置，再凭虚高的抵押品贷走约 1.15 亿美元，事后当事人还公开认领，声称这是"合法交易策略"。
6. **精度与舍入**：Solidity 的整数除法向下取整，单次误差小到可以忽略，但配合循环批量操作和闪电贷放大，舍入误差就是利润。这种攻击在收益聚合器里尤其常见。

汇总成一张表：

| 漏洞类型 | 一句话诊断 | 典型事故 | 本博客对应文章 |
| --- | --- | --- | --- |
| 重入攻击 | 转账在前、记账在后 | The DAO（约 360 万枚 ETH） | 《我是一个区块链黑客（第一篇）》 |
| 权限控制缺失 | 该设权限的没设，或用 tx.origin 鉴权 | tx.origin 钓鱼链 | 《Web3 中的授权与撤销授权》 |
| 预言机操纵 | 价格输入被操纵 | Mango Markets（约 1.15 亿美元） | 《预言机：DeFi 里的价格到底是从哪来的？》 |
| 整数溢出 | 0.8 以前的时代病，老合约仍有 | BEC 代币刷成天量 | — |
| 逻辑与经济模型 | 代码都对，规则组合起来能被利用 | Euler（1.97 亿美元） | — |
| 精度与舍入 | 向下取整的误差被攒成利润 | 收益聚合器多见 | — |

### 一个真实实例：Wormhole 的 19 天

Wormhole 这个案例值得单独算一遍，它把"修复没部署"的代价标得很清楚。时间线如下（数字按公开报道口径整理）：

| 时间 | 发生了什么 |
| --- | --- |
| 2022 年 1 月 14 日 | 签名验证漏洞的修复补丁提交到 Wormhole 的 GitHub 仓库，代码修好了，但没有部署到 Solana 链上合约 |
| 2022 年 2 月 2 日 | 链上跑的还是旧版。攻击者伪造守护人签名，无抵押铸出 120,000 枚 wETH，时值约 3.26 亿美元，就是第一节那个数字 |
| 同日稍后 | 其中 93,750 枚经桥转到以太坊主网（时值约 2.5 亿美元），开始套现 |
| 2022 年 2 月 3 日 | 幕后支持方 Jump Crypto 注入 120,000 ETH（约 3.25 亿美元）补上窟窿，用户资金完好 |

漏洞 1 月 14 日就修完了，问题出在修复没有部署到链上。从补丁提交到攻击发生，中间隔着约 19 天，足够做三轮审计、发两版公告，唯独没做部署这一件事。攻击者不需要找新漏洞。算一下三方的账：攻击者试图赚走约 3.26 亿，用户一分未损，真正掏钱的是 Jump，用约 3.25 亿美元补上了窟窿。

审了、修了、没上线，等于零。所以下文读报告清单的第一步，就是拿报告里的 commit 与链上合约地址对表。

## 三、一次审计是怎么跑的

正规审计大体四步：机器粗筛、人工细查、出报告、确认修复，一步比一步贵。

![一次审计的四步：静态分析、人工审查、报告按五级分级、确认修复](https://lucifer.ren/blog/images/web3/audit-pipeline.png)

第一步：静态分析，机器粗筛。 用 Slither 这类工具把代码扫一遍，几分钟内把已知模式标出来：重入的写法、`tx.origin` 的用法、没人接的返回值。好处是快、便宜；局限是它只认得已知的漏洞模式。后文我们自己跑一遍。

第二步：人工审查，费用的大头，也是价值的大头。 业务逻辑的问题机器看不出来：审业务逻辑有没有死循环、权限模型合不合理、经济模型能不能被闪电贷撬动，以及组合场景：A 协议的闪电贷加上 B 协议的定价机制再遇上你这个合约。Mango 那类漏洞，机器扫一百遍也扫不出来，全靠人读代码，审计费按周计价就是这个原因。

第三步：出报告，按严重度分级。 每条发现（finding，即查出来的每一个问题）带一个严重度标签（severity），行业通行的五级如下：

| 等级 | 官方含义 | 通俗地说 |
| --- | --- | --- |
| Critical | 资金可被直接盗取，几乎无需前置条件 | 门没锁，谁都能进来搬东西 |
| High | 资金损失概率高，触发条件现实可行 | 锁了，但钥匙就挂在门边 |
| Medium | 特定条件下造成有限损失或功能受限 | 窗户没关，得费点劲才爬得进来 |
| Low | 偏离最佳实践，存在间接风险 | 猫眼装反了，暂时出不了大事 |
| Informational | 建议与风格提示 | 建议把花盆从窗台上挪开 |

![severity 五级金字塔：Critical 在塔尖，意味着资金现在就能被偷；越往下越轻](https://lucifer.ren/blog/images/web3/audit-severity.png)

分级不是绝对的，同一条发现，不同公司可能给差一档的定级。看整体分布比抠单个标签更有意义。

第四步：修复确认（mitigation review），单独计费的又一轮服务。 项目方修复后，审计方复核补丁，把对应条目标成 mitigated（已缓解）。没修的条目会带着"未修复"或"已确认但不修"的标签留在报告里，这才是读报告时最该盯的地方，下一节展开。

## 四、怎么读一份审计报告：四步实操清单

拿到一份报告，按这个顺序看：

1. 先看 Scope（审计范围）。 审了哪些合约、对应哪个版本的 commit、部署地址是什么，全写在 Scope 里，范围之外的等于没查。Euler 就出在这：审的是旧版，出事的是新加的函数。拿到报告第一件事，就是拿它和项目当前公开的合约地址对表，看审的和跑在链上的是不是同一套代码。

   ![审计范围示意：Scope 之内是查过的，Scope 之外是没查的](https://lucifer.ren/blog/images/web3/audit-scope.png)

2. 搜有没有未修复的 Critical / High。 每条发现都有状态：已修复（mitigated）、已确认（acknowledged）、未修复（unresolved）。只要存在未修复的 Critical，这份报告的其他部分不用看了：项目方知道有问题还不修，剩下全是细节。
3. 看发现数量的同时看严重度分布。 50 条 Informational 不如 1 条 Critical 值得关注。数量多但全是低级别，说明代码有点草但骨架还行；数量少却藏着 Critical 才是要命的。
4. 核实报告是真的。 伪造审计报告是 rug 项目（卷款跑路的骗局项目）的常规操作：抄一份知名审计公司的排版，贴个 logo，一份唬人的 PDF 就出来了。去审计公司官网核对（多数公司有已发布报告的列表），核对项目名、报告编号和日期；项目方转贴的 PDF 在官网找不到对应条目，直接按 rug 处理。用户视角的快速排查清单，见[《上新币之前，先做这五项检查：Rug Pull 与貔貅盘识别》](https://lucifer.ren/blog/2026/11/08/web3-rug-pull/)。

"审计次数"会被 DeFi 保险协议当评分项，是因为单次审计有遗漏概率，多轮独立审计叠加能压低漏网的风险，[《DeFi 保险：谁来保护你的链上资产？》](https://lucifer.ren/blog/2026/04/22/web3-defi-insurance/ "DeFi 保险：谁来保护你的链上资产？")里"多轮审计 + 赏金计划的协议评分更高"是同一个逻辑。

## 五、自己动手：跑一次 Slither

说了这么多，不如亲手跑一遍。

Slither 是安全公司 Trail of Bits 开源的静态分析器，Solidity 审计的行业标配（工具官方仓库看[这里](https://github.com/crytic/slither)），pip 一行装好，对源码文件或区块浏览器（区块链的搜索引擎，能按合约地址查到它的代码）上验证过源码的合约地址都能跑，一条命令出结果。

```bash
# 安装 Slither（solc-select 是它的依赖，随装附带，用来管理 solc 版本）
pip install slither-analyzer

# 安装并切换到某个 solc 编译器版本
solc-select install 0.8.20
solc-select use 0.8.20
```

记一个安装时的坑：我在 macOS 上第一次安装时 `cbor2` 编译失败，原因是本机的 Rust 工具链太老，认不了新版 `cbor2` 的 Cargo 配置。先执行 `pip install cbor2==5.6.5` 绕过（或者用 `rustup update` 升级工具链）再装，就顺了。很多团队直接把 Slither 挂进 CI，让机器替人记环境。

接着写一个教学用的漏洞合约，三个函数各埋一个问题，看 Slither 能不能全扫出来：

```solidity
// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

// 教学用漏洞合约：请勿部署到任何真实网络
contract VulnerableBank {
    mapping(address => uint256) public balances;
    address public owner;

    constructor() {
        owner = msg.sender;
    }

    function deposit() public payable {
        balances[msg.sender] += msg.value;
    }

    // 漏洞一：先转账、后记账（重入）
    function withdraw() public {
        uint256 amount = balances[msg.sender];
        require(amount > 0, "No funds");
        (bool success, ) = msg.sender.call{value: amount}("");
        require(success, "Transfer failed");
        balances[msg.sender] = 0;
    }

    // 漏洞二：用 tx.origin 做鉴权
    function emergencyWithdraw() public {
        require(tx.origin == owner, "Not owner");
        payable(msg.sender).transfer(address(this).balance);
    }

    // 漏洞三：不检查底层调用的返回值
    function tip(address payable to, uint256 amount) public {
        require(balances[msg.sender] >= amount, "Insufficient");
        balances[msg.sender] -= amount;
        to.send(amount);
    }
}
```

跑起来只要一条命令（在合约文件所在目录执行）：

```bash
slither VulnerableBank.sol
```

以下是真实输出（同一个文件、同一条命令，篇幅原因只留了三个问题对应的发现，solc 编译警告和 arbitrary-send-eth、missing-zero-check、low-level-calls 等条目略去）：

```text
INFO:Detectors:
Detector: reentrancy-eth
Reentrancy in VulnerableBank.withdraw() (VulnerableBank.sol#18-24):
	External calls:
	- (success,None) = msg.sender.call{value: amount}() (VulnerableBank.sol#21)
	State variables written after the call(s):
	- balances[msg.sender] = 0 (VulnerableBank.sol#23)
	VulnerableBank.balances (VulnerableBank.sol#6) can be used in cross function reentrancies:
	- VulnerableBank.balances (VulnerableBank.sol#6)
	- VulnerableBank.deposit() (VulnerableBank.sol#13-15)
	- VulnerableBank.tip(address,uint256) (VulnerableBank.sol#33-37)
	- VulnerableBank.withdraw() (VulnerableBank.sol#18-24)
Reference: https://github.com/crytic/slither/wiki/Detector-Documentation#reentrancy-vulnerabilities-1
INFO:Detectors:
Detector: tx-origin
VulnerableBank.emergencyWithdraw() (VulnerableBank.sol#27-30) uses tx.origin for authorization: require(bool,string)(tx.origin == owner,Not owner) (VulnerableBank.sol#28)
Reference: https://github.com/crytic/slither/wiki/Detector-Documentation#dangerous-usage-of-txorigin
INFO:Detectors:
Detector: unchecked-send
VulnerableBank.tip(address,uint256) (VulnerableBank.sol#33-37) ignores return value by to.send(amount) (VulnerableBank.sol#36)
Reference: https://github.com/crytic/slither/wiki/Detector-Documentation#unchecked-send
INFO:Slither:VulnerableBank.sol analyzed (1 contracts with 102 detectors), 8 result(s) found
```

三个问题都扫出来了：`reentrancy-eth` 连"外部调用在第 21 行、状态写入在第 23 行"都标出来了，`tx-origin` 和 `unchecked-send` 也命中，还多报了几个我没打算埋的（比如 `tip` 收款地址没做零地址检查）。两点要注意：一是 Slither 内置了 102 个检测器，输出末尾那行是汇总；二是它报的是可疑模式，算不算真漏洞、能不能被利用，需要人判断。这是静态分析的局限，也是人工审查收费的原因。

## 六、自研扫描器：一百行看懂静态分析的骨架

Slither 的原理不复杂：把代码变成结构化数据，然后用一堆检测器做模式匹配。

下面写一个玩具版 mini_auditor。它不解析真正的 Solidity，而是输入一份合约特征描述（函数列表、修饰符、语句序列），用正则（按文本外形逐条比对的匹配规则）检测三类模式：重入嫌疑（外部转账发生在状态更新之前）、`tx.origin` 鉴权、未检查返回值的转账调用，并输出带 severity 的报告。

抓重入的办法是看语句的先后顺序：外部转账出现的位置，后面还有没有"记账"语句。有，就是先转账后记账，报 Critical。

下面这一百来行代码就是把上面这段话写成 Python，输出和解读跟在后面。

```python
#!/usr/bin/env python3
# mini_auditor —— 漏洞模式扫描器（教学版）
# 它不解析真正的 Solidity，而是吃一份"合约特征描述"：函数列表、修饰符、语句序列。
# 用正则做模式匹配，演示静态分析的思路——Slither 内部也是同一个方向，只是它更全面。
# 检测三类模式：① 重入嫌疑 -> Critical  ② tx.origin 鉴权 -> High  ③ 转账返回值未检查 -> Medium

import re

EXTERNAL_CALL_RE = re.compile(r"\.(call\{|send\(|transfer\(|delegatecall\{)")
STATE_WRITE_RE = re.compile(r"^[A-Za-z_]\w*\[[^\]]+\]\s*(?:\+|-)?=")  # balances[x] = / -= / +=
TX_ORIGIN_RE = re.compile(r"tx\.origin")
BOOL_CAPTURE_RE = re.compile(r"^\s*\(\s*bool\s")                      # (bool ok, ) = ... 接住了返回值
SEVERITY_ORDER = ["Critical", "High", "Medium", "Low", "Informational"]


def is_unchecked(stmt):
    """返回值有没有被接住？(bool ...)=、require/if 包裹、== / != 都算接住了"""
    return not (BOOL_CAPTURE_RE.match(stmt) or "require" in stmt
                or stmt.startswith("if") or "==" in stmt or "!=" in stmt)


def scan_function(contract, func):
    findings = []
    guarded = any("nonReentrant" in m for m in func["modifiers"])
    calls = [i for i, s in enumerate(func["statements"]) if EXTERNAL_CALL_RE.search(s)]
    writes = [i for i, s in enumerate(func["statements"]) if STATE_WRITE_RE.match(s)]

    # 模式①：外部转账在前、状态写入在后 = 教科书式重入；有 nonReentrant 修饰符就跳过
    if guarded:
        findings.append({
            "severity": "Informational",
            "title": f"{contract}.{func['name']}: 使用了 nonReentrant 修饰符",
            "detail": "外部调用受重入锁保护，模式①未触发",
            "fix": "无需处理",
        })
    else:
        for ci in calls:
            later = [w for w in writes if w > ci]
            if later:
                findings.append({
                    "severity": "Critical",
                    "title": f"重入嫌疑：{contract}.{func['name']}",
                    "detail": (f"第 {ci + 1} 条语句发起外部转账"
                               f"「{func['statements'][ci]}」，状态更新却排在"
                               f"第 {later[0] + 1} 条「{func['statements'][later[0]]}」"),
                    "fix": "按 检查-效果-交互 模式重排：先更新状态，再做外部调用；或加 nonReentrant",
                })

    for i, s in enumerate(func["statements"]):
        # 模式②：tx.origin 鉴权
        if TX_ORIGIN_RE.search(s):
            findings.append({
                "severity": "High",
                "title": f"tx.origin 鉴权：{contract}.{func['name']}",
                "detail": f"第 {i + 1} 条语句「{s}」用 tx.origin 校验身份，钓鱼合约可冒充调用者",
                "fix": "改用 msg.sender；多步操作场景改用 nonce 或多签校验",
            })
        # 模式③只查 send 和 call：send 失败返回 false、call 失败返回 (false,)，都不会自动回滚；
        # transfer 失败会自动 revert，无需人工检查
        if (".send(" in s or ".call{" in s) and is_unchecked(s):
            findings.append({
                "severity": "Medium",
                "title": f"未检查转账返回值：{contract}.{func['name']}",
                "detail": f"第 {i + 1} 条语句「{s}」忽略了返回值，转账失败会被无声吞掉，账目错位",
                "fix": "接住返回值并 require 校验，或改用失败即回滚的 transfer",
            })
    return findings


def scan(contract):
    findings = []
    for func in contract["functions"]:
        findings.extend(scan_function(contract["name"], func))
    return findings


def report(contract, findings):
    n_stmt = sum(len(f["statements"]) for f in contract["functions"])
    lines = [
        "=" * 62,
        f"mini_auditor 扫描报告  目标合约: {contract['name']}"
        f"（{len(contract['functions'])} 个函数，{n_stmt} 条语句）",
        "=" * 62,
    ]
    for f in findings:
        lines += [
            f"[{f['severity']:>13}] {f['title']}",
            f"               详情: {f['detail']}",
            f"               建议: {f['fix']}",
        ]
    counts = {s: 0 for s in SEVERITY_ORDER}
    for f in findings:
        counts[f["severity"]] += 1
    summary = "、".join(f"{counts[s]} 个 {s}" for s in SEVERITY_ORDER if counts[s]) or "未发现命中模式"
    lines += ["-" * 62, f"扫描完成: {summary}",
              "免责声明: 基于特征描述的模式粗筛，仅用于教学，不能替代真实审计"]
    return "\n".join(lines)


if __name__ == "__main__":
    # 样本一：带病合约——三个漏洞各埋一个
    VULNERABLE_BANK = {
        "name": "VulnerableBank",
        "functions": [
            {"name": "withdraw", "modifiers": [], "statements": [
                "uint256 amount = balances[msg.sender]",
                'require(amount > 0, "No funds")',
                '(bool ok, ) = msg.sender.call{value: amount}("")',  # 外部转账
                "balances[msg.sender] = 0",                            # 记账排在了后面
            ]},
            {"name": "emergencyWithdraw", "modifiers": [], "statements": [
                'require(tx.origin == owner, "Not owner")',            # tx.origin 鉴权
                "payable(msg.sender).transfer(address(this).balance)",
            ]},
            {"name": "tip", "modifiers": [], "statements": [
                "balances[msg.sender] -= amount",
                "to.send(amount)",                                     # 返回值没人接
            ]},
        ],
    }

    # 样本二：同一业务的"整改后"版本——检查-效果-交互 + 重入锁 + 返回值检查
    SAFE_BANK = {
        "name": "SafeBank",
        "functions": [
            {"name": "withdraw", "modifiers": ["nonReentrant"], "statements": [
                "uint256 amount = balances[msg.sender]",
                'require(amount > 0, "No funds")',
                "balances[msg.sender] = 0",                            # 先记账
                '(bool ok, ) = msg.sender.call{value: amount}("")',    # 后转账
                'require(ok, "Transfer failed")',                      # 返回值接住
            ]},
        ],
    }

    print(report(VULNERABLE_BANK, scan(VULNERABLE_BANK)))
    print()
    print(report(SAFE_BANK, scan(SAFE_BANK)))
```

用 `python3 mini_auditor.py` 跑它，以下是真实输出：

```text
==============================================================
mini_auditor 扫描报告  目标合约: VulnerableBank（3 个函数，8 条语句）
==============================================================
[     Critical] 重入嫌疑：VulnerableBank.withdraw
               详情: 第 3 条语句发起外部转账「(bool ok, ) = msg.sender.call{value: amount}("")」，状态更新却排在第 4 条「balances[msg.sender] = 0」
               建议: 按 检查-效果-交互 模式重排：先更新状态，再做外部调用；或加 nonReentrant
[         High] tx.origin 鉴权：VulnerableBank.emergencyWithdraw
               详情: 第 1 条语句「require(tx.origin == owner, "Not owner")」用 tx.origin 校验身份，钓鱼合约可冒充调用者
               建议: 改用 msg.sender；多步操作场景改用 nonce 或多签校验
[       Medium] 未检查转账返回值：VulnerableBank.tip
               详情: 第 2 条语句「to.send(amount)」忽略了返回值，转账失败会被无声吞掉，账目错位
               建议: 接住返回值并 require 校验，或改用失败即回滚的 transfer
--------------------------------------------------------------
扫描完成: 1 个 Critical、1 个 High、1 个 Medium
免责声明: 基于特征描述的模式粗筛，仅用于教学，不能替代真实审计

==============================================================
mini_auditor 扫描报告  目标合约: SafeBank（1 个函数，5 条语句）
==============================================================
[Informational] SafeBank.withdraw: 使用了 nonReentrant 修饰符
               详情: 外部调用受重入锁保护，模式①未触发
               建议: 无需处理
--------------------------------------------------------------
扫描完成: 1 个 Informational
免责声明: 基于特征描述的模式粗筛，仅用于教学，不能替代真实审计
```

有问题的 VulnerableBank 三个问题各报一条；改过的 SafeBank 只剩一条 Informational。

和上一节 Slither 的结果对照一下：同一个 `withdraw`，Slither 报 `reentrancy-eth`，这里报 Critical 重入嫌疑；同一个 `tx.origin`，两边都抓到了。区别只在覆盖面，它有 102 个检测器，这里有 3 个正则，思路是一样的：机器先筛，人再判断。真实的审计公司在这之上还有更重的工具：MythX 这类深度分析平台、Echidna 这类模糊测试工具（用海量随机输入去跑合约，看它会不会出问题）、Certora 这类形式化验证（用数学证明合约在所有情况下都按规则行事）。经济模型能不能被人利用，目前只能靠人。

## 七、漏洞赏金：白帽的正当获利路径

审计之外的另一道防线是漏洞赏金，代表平台是 [Immunefi](https://immunefi.com/)。白帽发现漏洞，通过平台披露给项目方，换取赏金；项目方花钱在漏洞被利用之前买到修复时间。

规模上，Wormhole 在这里付出过 1000 万美元的单笔赏金（史上最大之一），LayerZero 挂出过 1500 万美元的赏金上限，整个平台累计发放的赏金已上亿美元。对有能力找到漏洞的人，这是一条正当且收入可观的职业路径。

所以[《DeFi 保险：谁来保护你的链上资产？》](https://lucifer.ren/blog/2026/04/22/web3-defi-insurance/ "DeFi 保险：谁来保护你的链上资产？")里说"Immunefi 赏金 + 多轮审计的协议更安全"：赏金计划把攻击者的算盘翻了过来。同样发现一个 Critical，偷偷利用可能吃官司、只能赚一次，走 Immunefi 报告则合法、拿钱、还能上排行榜。这是除审计之外性价比最高的安全投入。

边界也要说清：没授权就把资金搬走的，不叫白帽，叫犯罪。Mango 那位当事人事后声称自己是"合法利用市场规则"，结果被 CFTC、SEC、DOJ（美国的商品期货委员会、证券交易委员会和司法部）三家起诉，刑事定罪虽然在 2025 年被推翻，但这场耗时数年的官司本身就说明，绕过赏金计划直接搬走资金，法律不会自动站在你这一边。发现漏洞，先找 Immunefi 或项目方的官方渠道。

## 总结

回答开头四个问题：

- **审计是什么**：时间盒内的抽检，是防御纵深的一环，不是保险单，Euler 和 Wormhole 就是例子。
- **谁在审**：Slither 这类工具做秒级机器粗筛，审计工程师做人工细查（业务逻辑、经济模型、组合场景占大头），最后确认修复，按 Critical 到 Informational 五级出报告。
- **报告怎么读**：看 Scope 对不对表、搜未修复的 Critical/High、看严重度分布而不只是数量、去审计公司官网验真，伪造审计是 rug 项目的常规操作。
- **普通人能不能自己跑**：能。Slither 一条命令扫源码或地址；一百行 Python 也能写个玩具扫描器，抓出教科书级的重入。

## 相关阅读

- [《我是一个区块链黑客（第一篇）》](https://lucifer.ren/blog/2025/03/01/web3-hacker-1/ "我是一个区块链黑客（第一篇）")：重入攻击的代码级拆解
- [《预言机：DeFi 里的价格到底是从哪来的？》](https://lucifer.ren/blog/2026/11/03/web3-oracle/)：预言机操纵，当代 DeFi 被黑第一大类
- [《DeFi 保险：谁来保护你的链上资产？》](https://lucifer.ren/blog/2026/04/22/web3-defi-insurance/ "DeFi 保险：谁来保护你的链上资产？")：审计次数作为风险评分项、Immunefi 赏金
- [《上新币之前，先做这五项检查：Rug Pull 与貔貅盘识别》](https://lucifer.ren/blog/2026/11/08/web3-rug-pull/)：本文是专业审计视角，那篇是用户掏钱前的快速检查
- [《Web3 中的授权与撤销授权》](https://lucifer.ren/blog/2025/04/02/web3-approve/ "Web3 中的授权与撤销授权")：权限模型，审计的重点之一

