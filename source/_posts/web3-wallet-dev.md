---
title: 钱包开发（续）：助记词、HD 派生与地址的来龙去脉
tags: [区块链, web3, 钱包, 密码学]
categories:
  - [区块链]
date: 2026-11-01
---

在 [《Web3 的入口 - 区块链钱包》](https://lucifer.ren/blog/2025/02/16/web3-wallet/ "Web3 的入口 - 区块链钱包") 的结尾说过，钱包开发的细节要专门写一篇，这篇补上。

那篇文章留了三个没讲清楚的问题：私钥从哪来？助记词怎么变成私钥？地址怎么从公钥算出来？而且旧文的示例里把公钥直接当地址用（就是 `get_address()` 里返回的那串 hex），真实的推导不是这样，本文补上。

全程的路线是：

熵 → 助记词 → 种子 → 派生路径 → 私钥 → 公钥 → 地址

"同一套助记词能同时管理以太坊、比特币、Solana 上无数个钱包"，靠的就是这条线，依据是三份 BIP 规范（BIP39、BIP32、BIP44）。本文全程代码驱动，每段代码我都真实跑过，建议跟着敲一遍。

<!-- more -->

## 私钥：一个 256 位的随机数

私钥就是一个 256 位的随机数（256 个 0/1，即 32 字节），没有任何格式上的魔法。

谁拿到这个数，谁就能动这个地址上的资产，链上只认数不认人。所以圈子里那句"not your keys, not your coins"说的就是：私钥不在你手里，币就不算你的。

硬要说约束的话，是这个数必须落在 1 到 n-1 之间，n 是 secp256k1 椭圆曲线的阶（一个略小于 2^256 的素数）。也就是说，你的私钥只是从约 2^256 个数字里挑出来的一个。

"随机"很重要。拿生日、手机号当私钥，黑客不用破解密码学，试一圈生日就能把资产转走。所以正经钱包都用密码学安全的随机源（`os.urandom`、硬件真随机数）来生成。

那不停地猜数字，能不能撞上别人的私钥？2^256 ≈ 1.16 × 10^77，可观测宇宙的原子总数大约是 10^80 量级，暴力猜中某个特定私钥的概率约等于零。历史上丢币的案例，99% 是人祸，不是密码学被攻破。

## 公钥：私钥乘以曲线上的固定点

有了私钥 k，公钥是椭圆曲线上的乘法：

```
公钥 P = k × G
```

G 是 secp256k1 曲线上一个固定的基点，不是秘密，全世界的钱包用的是同一个 G。

曲线方程和域运算本文不展开，只需要记住两点：

- **正推容易**：知道 k 和 G，算 P 只是一堆固定规则的加法，毫秒级完成。
- **反推不可行**：知道 P 和 G，想反推出 k，是著名的椭圆曲线离散对数问题，目前没有任何已知的快速算法。

所以公钥可以随便给人看，私钥不能丢。用 Python 的 `ecdsa` 库演示（`pip install ecdsa`）：

```python
import os
from ecdsa import SigningKey, SECP256k1

# 私钥的本质：一个落在 1 ~ n-1 之间的 256 位随机数
n = SECP256k1.order
print("曲线阶 n =", hex(n))

priv = int.from_bytes(os.urandom(32), "big") % n  # 约束在曲线阶之内
sk = SigningKey.from_secret_exponent(priv, curve=SECP256k1)
pub = sk.verifying_key.to_string()  # 64 字节 = X(32) + Y(32)
print("私钥:", hex(priv))
print("公钥:", pub.hex())
```

真实运行输出：

```text
曲线阶 n = 0xfffffffffffffffffffffffffffffffebaaedce6af48a03bbfd25e8cd0364141
私钥: 0x131006660e89706acad506d025714ddd01194c10dbcc153c259d959c61b8462d
公钥: 1a8f1b783b0ff9d1ef7e9693bde8f3939d9c6dd80dfb9fc7fdeeba699982a8cf2bb292334361407f8e2257441cb7c292787c00a9b16b451228302bc9646d9364
```

（私钥是随机生成的，你跑出来会是另一对私钥公钥，曲线阶 n 则永远是这个值。）

看输出：私钥是一个大整数；公钥是 128 个 hex 字符，即 64 字节：曲线点的 X 坐标 32 字节 + Y 坐标 32 字节。公钥就是曲线上的一个点。前面再拼一个 `04` 前缀，就是完整的 65 字节非压缩格式（`04 || X || Y`）。算地址时会用到这个结构。

## BIP39：把随机数变成助记词

一个 256 位的私钥，用 hex 写出来是 64 个字符（hex 就是十六进制：用 0~9 和 a~f 这 16 个符号表示数，两个符号正好表示一个字节）。手抄 64 个十六进制字符，抄错一个资产就没了，人也记不住。

BIP39 的做法是把随机数换成单词：它准备了一张 2048 个单词的词表，把 0/1 串映射成 12 个单词。

完整流程是这样的：

1. **生成熵**：128 位熵，也就是 16 字节随机数（熵是密码学的叫法，指不可预测的随机数据）；
2. **算校验位**：对熵做 SHA256（一种哈希函数，哈希就是把任意数据压成一串固定长度的值，原文变一点结果就完全不同），取结果的前 4 位作为校验和，用来发现抄错；
3. **拼起来**：熵（128 bit）+ 校验和（4 bit）拼成 132 bit；
4. **切段**：切成 12 段，每段 11 bit；
5. **查词表**：每段 11 bit 是一个 0~2047 的数字，作为下标去查 2048 个单词的词表，得到 12 个单词。

反过来（导入助记词恢复钱包）也一样：12 个词查回 12 个下标，拼回 132 bit，重新算一遍 SHA256 验证校验和，再取出熵。校验位的作用就在这：抄错一个词，拼出来的 bit 序列大概率过不了校验，钱包直接报错，不会默默恢复出一个空钱包。词表和规范的官方原文看[这里](https://github.com/bitcoin/bips/blob/master/bip-0039.mediawiki "BIP-0039: Mnemonic code for generating deterministic keys")。

最后一步，把助记词变成种子，用的是 PBKDF2，一种故意设计得很慢的密钥推导函数。慢是为了拖暴力破解：攻击者每试一个助记词，都得跑完 2048 轮哈希，成本变成 2048 倍。

```python
import hashlib

# 核心调用示意：密码 = 助记词，盐 = "mnemonic" + passphrase，2048 轮迭代
# （mnemonic 用下文动手环节的 mini 词表演示值；passphrase 是可选项，这里先取空串）
mnemonic = "abstract abandon ability"
passphrase = ""
salt = ("mnemonic" + passphrase).encode("utf-8")
seed = hashlib.pbkdf2_hmac("sha512", mnemonic.encode("utf-8"), salt, 2048)
print("种子:", seed.hex())
```

输入是助记词（当密码）和 `mnemonic + passphrase`（当盐，盐是密码学的叫法：一段公开的附加数据，让同样的输入也能算出不同的结果），迭代 2048 轮，产出 512 位的种子。passphrase 是可选项，圈内叫"第 25 个词"：同一个助记词配不同的 passphrase，算出的种子完全不同。

> 下文动手环节里，我用了一张只有 16 个词的 mini 词表演示（索引从 11 bit 缩到 4 bit）。这是纯粹的教学简化，真实的 BIP39 词表是 2048 个词 × 11 bit 索引，流程一模一样，只是规模不同。别拿 mini 词表生成的"助记词"去管理资产。

## BIP32/BIP44：HD 钱包与派生路径

链这么多，每条链又要管理一堆地址。如果每生成一个新地址就要重新备份一次私钥，备份会很麻烦。

BIP32 提出的方案叫 HD 钱包（Hierarchical Deterministic，分层确定性）：种子生成一个主密钥，主密钥一层层往下推导出子密钥，像一棵树。树上的每个密钥由路径唯一确定。"确定性"指的是：同样的种子，长出来的树一模一样；同样的路径，推导出的密钥一模一样。所以不需要保存每个私钥，只要记住助记词，用的时候现场算。

### CKD：子密钥怎么推导

从父密钥推子密钥的过程叫 CKD（Child Key Derivation，子密钥推导），核心是一次 HMAC-SHA512：输入两段数据，输出 64 字节看起来完全随机的结果，且没法从结果倒推出输入。

```
I = HMAC-SHA512(key = 父 chain code, data = 父密钥 || 索引(4字节))
```

输出 64 字节，分成两半：

- **左 256 bit（IL）**：参与计算 `子私钥 = (IL + 父私钥) mod n`，mod 是除以 n 取余数；
- **右 256 bit（IR）**：子 chain code，往下推导下一级时继续用。

chain code 是随密钥一起派生的 32 字节随机值，每推导一级就换一个，所以同一个索引在不同层级推导出的密钥完全不同。

### hardened 派生与普通派生

派生路径里的撇号（`44'`）表示 hardened（强化）派生，索引要加上 2^31（2147483648，也就是把索引的最高位设为 1）。两者的区别在推导时用父私钥还是父公钥：

- **hardened**：data 用父私钥参与。没有父私钥就推不出子私钥，更安全，但只持有公钥的一方推不了；
- **普通**：data 用父公钥参与。好处是只读钱包（只看余额不动钱）可以不碰私钥，直接派生出所有子地址来监听余额；风险是，如果某个子私钥连同父公钥、chain code 一起泄漏，攻击者能反推出父私钥。

所以 BIP44 的设计是：purpose、coin type、account 这几级全部用 hardened，把不同账户隔离；change 和 address_index 两级用普通派生，方便只读钱包。

### m/44'/60'/0'/0/0：逐级定位

这是最常见的"以太坊第一个账户"的派生路径，含义是逐级定位：

| 段 | 含义 |
| --- | --- |
| `m` | 主密钥（master），由种子直接生成 |
| `44'` | purpose，固定为 44，表示"我遵循 BIP44 标准" |
| `60'` | coin type，币种编号，60 是以太坊在 SLIP-44 注册表里的编号（一份全网通用的币种编号对照表） |
| `0'` | account，账户序号，第 0 个账户（hardened，账户之间互相隔离） |
| `0` | change，0 = 外部链（收款地址），1 = 找零链 |
| `0` | address_index，该链条下的第 0 个地址 |

树长这样：

![HD 派生树：种子往下逐级派生密钥，路径就是从树根走到某个密钥的路线](https://lucifer.ren/blog/images/web3/wallet-hd-tree.png)

想要第二个账户，把 account 从 0 改成 1（`m/44'/60'/1'/0/0`）。想要第二个收款地址，把最后的 address_index 从 0 改成 1，以此类推。

> 要说明的是：真实的 BIP32 实现里，普通派生时子公钥还需要一步椭圆曲线点加法（`子公钥 = 父公钥 + IL×G`）才能和子私钥对应上。本文的演示只跑 HMAC-SHA512 和私钥层面的模加，展示的是派生的结构，省略了椭圆曲线那一步。

## 地址：对公钥做哈希，取后 20 字节

旧文里我把公钥直接当地址用，真实的以太坊地址是这样算的：

```
Keccak-256(非压缩公钥去掉 04 前缀的 64 字节) 的最后 20 字节
```

也就是对 `X || Y` 那 64 字节做 Keccak-256 哈希（以太坊选定的哈希函数，和前面算校验和用的 SHA256 不是同一个函数），丢掉前 12 字节，剩下 20 字节（40 个 hex 字符）就是地址。

哈希是单向的，没法从地址反推出公钥，更别说私钥。

> 注意：这里的 Keccak-256 和 NIST 标准的 SHA3-256 不是同一个函数。Keccak 赢得了 SHA3 竞赛之后，NIST 把填充规则改了才发布为 SHA3。以太坊选在改动之前就用上了原始版 Keccak，所以 `keccak256(m) != sha3_256(m)`。用标准库的 SHA3 算地址，会算出一个没人拥有的地址，这是经典坑。

### EIP-55：用大小写做校验

以太坊地址不区分大小写，`0xabc` 和 `0xABC` 是同一个地址。问题是转账时抄错一个字母，没人拦你，钱就转错了。

EIP-55 的做法：对地址的小写形式再算一次 Keccak-256，用哈希结果的每个 nibble（4 bit）决定对应位置字母的大小写（nibble ≥ 8 就大写）。数字不受影响。这样字母的大小写就成了一层校验：抄错一个字母，校验就对不上，钱包会拒绝转账。下面动手环节会演示。

### 比特币那边：UTXO 模型与账户模型

比特币的地址是另一套：早期地址用 Base58Check 编码（特意去掉了 `0OIl` 这些容易看混的字符），SegWit 之后用 Bech32（`bc1` 开头），编码细节本文不展开。

更值得对照的是记账方式：

- **比特币**：UTXO 模型（Unspent Transaction Output）。账本里没有"余额"字段，只有一堆没被花掉的输出。余额是这些输出面额的总和。花 1 个 BTC，实际是销毁一个或几个旧输出，再生成新的：一个给对方，一个找零给自己。
- **以太坊：账户模型**。每个地址是一个账户对象，自带余额字段。转账就是把 A 的余额减一点、B 的加一点。

[《从零开始构建区块链》](https://lucifer.ren/blog/2024/11/22/web3-zero-to-one/ "《从零开始构建区块链》") 里那个 `balances` 字典就是账户模型。旧文玩具链的交互逻辑更像以太坊，因为账户模型写起教学代码来简单，UTXO 光是找零逻辑就要多写两百行。

## 同一套助记词，为什么能管多条链

![同一套助记词派生多条链：ETH 走 m/44'/60' 加 secp256k1，SOL 走 m/44'/501' 加 ed25519](https://lucifer.ren/blog/images/web3/wallet-multichain.png)

把前面的串起来：

1. **BIP39 让助记词变成唯一的种子**，这一步和链无关；
2. **BIP32 让种子推导出一整棵密钥树**，这一步也和链无关；
3. **BIP44 给每条链分配了一个 coin type**，以太坊是 60，比特币是 0，Solana 是 501。

所以多链钱包就是：同一棵密钥树上，每条链用自己的分支。EVM 系的链（EVM 即以太坊虚拟机，以太坊上跑智能合约的运行环境；Base、BNB Chain、Polygon 都兼容它）共用 `m/44'/60'`，因为它们的地址格式都一样。

有一点要说明：Solana 用的是 ed25519 曲线（不是 secp256k1），派生算法的细节也有差异，所以严格说是同一个种子沿不同路径和曲线派生，不只是换个 coin type。这也是旧文"多链支持"一节里 `SolanaWallet` 要单独实现的原因：曲线和派生都得适配。

## 动手：从熵到地址跑一遍

把整条链路用 Python 跑一遍，全程路线如下：

![从熵到地址的完整流程：每一步做了什么标在箭头上](https://lucifer.ren/blog/images/web3/wallet-pipeline.png)

结论先说：熵 → 助记词 → 种子 → 一整棵密钥树 → 每个地址，全程是确定性计算，同一套助记词，在任何设备、任何钱包软件上算出的地址都一模一样。下面用真实代码把每一步跑一遍。

三段代码是真实串联的：第一段算出的种子喂给第二段，第二段推出的私钥喂给第三段。依赖安装：`pip install ecdsa eth-account`（第二段只用标准库）。

### 第一步：熵 → 助记词 → 种子

先看代码：

```python
import hashlib
import os

# mini 词表：真实 BIP39 英文词表的前 16 个词（完整词表有 2048 个词，这里是教学简化）
WORDLIST = [
    "abandon", "ability", "able", "about", "above", "absent", "absorb",
    "abstract", "absurd", "abuse", "access", "accident", "account",
    "accuse", "achieve", "acid",
]

# 第一步：生成熵。真实 BIP39 用 128 bit（16 字节），这里用 8 bit（1 字节）方便演示
entropy = os.urandom(1)
print("熵（8 bit）:", entropy.hex())

# 第二步：取 SHA256(熵) 的前 4 bit 作为校验和（真实 BIP39 同款套路）
checksum = hashlib.sha256(entropy).digest()[0] >> 4
print("校验和（4 bit）:", bin(checksum)[2:].zfill(4))

# 第三步：熵 + 校验和 拼成 12 bit，切成 3 段 x 4 bit，每段当索引查词表
bits = bin(int.from_bytes(entropy, "big"))[2:].zfill(8) + bin(checksum)[2:].zfill(4)
print("拼接结果（12 bit）:", bits)

words = []
for i in range(3):
    index = int(bits[i * 4:(i + 1) * 4], 2)  # 4 bit 索引 -> 16 选 1
    words.append(WORDLIST[index])
    print(f"  第 {i} 段 {bits[i * 4:(i + 1) * 4]} -> 索引 {index} -> {WORDLIST[index]}")

mnemonic = " ".join(words)
print("助记词:", mnemonic)

# 第四步：校验和验证（钱包帮你恢复助记词时做的就是这件事）
def verify(ws):
    idxs = [WORDLIST.index(w) for w in ws]
    bs = "".join(bin(i)[2:].zfill(4) for i in idxs)
    ent = int(bs[:-4], 2).to_bytes(1, "big")
    return bin(hashlib.sha256(ent).digest()[0] >> 4)[2:].zfill(4) == bs[-4:]

print("校验通过:", verify(words))

# 抄错一个词（换成词表里的另一个词）试试
bad = words.copy()
bad[1] = "abandon" if bad[1] != "abandon" else "acid"
print("抄错后的助记词:", " ".join(bad))
print("抄错后校验通过:", verify(bad))

# 第五步：PBKDF2 从助记词导出 512 bit 种子（这一步与真实 BIP39 完全一致）
passphrase = ""  # BIP39 的可选"第 25 个词"
seed = hashlib.pbkdf2_hmac("sha512", mnemonic.encode("utf-8"),
                           b"mnemonic" + passphrase.encode(), 2048)
print("种子（512 bit）:", seed.hex())

# 同样的助记词，换个 passphrase，种子完全不同
seed2 = hashlib.pbkdf2_hmac("sha512", mnemonic.encode("utf-8"),
                            b"mnemonic" + b"lucifer", 2048)
print("带 passphrase 的种子:", seed2.hex())
```

真实运行输出（熵是随机的，你跑出来的值会不同，流程一致）：

```text
熵（8 bit）: 70
校验和（4 bit）: 0001
拼接结果（12 bit）: 011100000001
  第 0 段 0111 -> 索引 7 -> abstract
  第 1 段 0000 -> 索引 0 -> abandon
  第 2 段 0001 -> 索引 1 -> ability
助记词: abstract abandon ability
校验通过: True
抄错后的助记词: abstract acid ability
抄错后校验通过: False
种子（512 bit）: c3b40dfbaadd3376c57de1030ab4a741904db444bc8a316e7eb33f870f6d2e020b490120e6e512d3ff5e5a1b54a818b69bab9db789c80f1a96644d6d223eb4d2
带 passphrase 的种子: 6260cb49db028a6d02461bda3ff00457906404a8b93942f7d57322fee572609361cab35e8f72c784e319bdb8866e9e605ef4af3daef88542c10333734d34948e
```

重点看输出最后几行：

- 抄错一个词，校验立刻 `False`，这就是校验位的作用；
- 同样的助记词，加一个 passphrase `lucifer`，种子完全不同，这就是"第 25 个词"的作用。

### 第二步：种子 → m/44'/60'/0'/0/0

拿着上一步算出的种子，沿标准路径逐级推导。简化点前文已标注：普通派生时真实实现用的是父公钥（并涉及椭圆曲线运算），这里统一用父私钥演示结构：

```python
import hashlib
import hmac

# 上一步 PBKDF2 导出的 512 bit 种子（演示用，直接写死）
seed = bytes.fromhex(
    "c3b40dfbaadd3376c57de1030ab4a741904db444bc8a316e7eb33f870f6d2e020"
    "b490120e6e512d3ff5e5a1b54a818b69bab9db789c80f1a96644d6d223eb4d2"
)

# secp256k1 曲线的阶 n（私钥必须落在 1 ~ n-1 之间）
N = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141

# 主密钥生成：HMAC-SHA512(密钥="Bitcoin seed", 数据=种子)
I = hmac.new(b"Bitcoin seed", seed, hashlib.sha512).digest()
key, chain_code = I[:32], I[32:]
print("m        私钥:", key.hex())
print("m        链码:", chain_code.hex())

def ckd(key, chain_code, index, hardened):
    # 简化版子密钥推导（CKD）
    # hardened 派生的索引要加上 0x80000000，普通派生不加
    idx = index + 0x80000000 if hardened else index
    data = key + idx.to_bytes(4, "big")
    I = hmac.new(chain_code, data, hashlib.sha512).digest()
    offset, new_cc = I[:32], I[32:]
    # 子私钥 = (偏移 + 父私钥) mod n，这个整数加法是真实 BIP32 的做法
    child = ((int.from_bytes(offset, "big") + int.from_bytes(key, "big"))
             % N).to_bytes(32, "big")
    return child, new_cc

# 逐级派生 m/44'/60'/0'/0/0
path = [("44'", 44, True), ("60'", 60, True), ("0'", 0, True),
        ("0", 0, False), ("0", 0, False)]
for label, index, hardened in path:
    key, chain_code = ckd(key, chain_code, index, hardened)
    kind = "hardened" if hardened else "normal  "
    print(f"m/.../{label:<4} ({kind}) 私钥: {key.hex()}")
    print(f"           链码: {chain_code.hex()}")
```

真实运行输出：

```text
m        私钥: bead5d1f4dc7aae04363a25201d3a64605281d20e967ba3c5a233ee7d9ff412e
m        链码: 22d70672b4cf7fe4d9b81d593a7aee35b00d6258a2574e0b8ada2d4bcbf4f387
m/.../44'  (hardened) 私钥: a0194bee994bf6c82bd0bde2892c5163cee5399f77e3efba805c731fbd84f466
           链码: b31852a1ac9d37b13912b5fbb53bad42750b28aafc1d4a9307490e37bebd04fe
m/.../60'  (hardened) 私钥: 5e8ccbb878c85112f1b134496ced95e7bc19c255f43d2a990ba3489cb40eb643
           链码: 6ece86ae48b831529f2b13741d1b53123caf58c16ac83df9be52d68c478f4fcc
m/.../0'   (hardened) 私钥: 19240f047209a2a9624de675d78032951a523eeb19535c6ea0cd14690d1b4765
           链码: 511ab77096ee56c02f8afca5ccbe1be9ca567ae1446601a2f1b71d4a1c2b4a93
m/.../0    (normal  ) 私钥: 3e1115ff3f6dedef6f44af5da3012ff768a623abb1e369fa7e75c0a3782d693c
           链码: 471d4a523dcd58dc44ed07e3e5a31951f2fc502419a0d9892c43fb8853e207ab
m/.../0    (normal  ) 私钥: 4e97676d8746ce5ccadf86f6b63f93a185a429e243980870a621fd5602eb39f2
           链码: d309c9aab7192d15c530ae123da04208eec1ac8bb03de57a6e92f7dbb4c8afe4
```

每走一级，chain code 都换了一个。最后一行 `4e97676d...` 就是这套助记词在以太坊上的第一个账户私钥（按简化演示口径）。

### 第三步：私钥 → 公钥 → 地址

最后是真实推导（依赖 `pip install ecdsa eth-account`），并用官方库交叉验证手推的结果：

```python
import eth_utils
from ecdsa import SigningKey, SECP256k1

# 上一步 m/44'/60'/0'/0/0 派生出的私钥
private_key_hex = "4e97676d8746ce5ccadf86f6b63f93a185a429e243980870a621fd5602eb39f2"

# 第一步：私钥 -> 公钥（椭圆曲线乘法：正推容易，反推不可行）
sk = SigningKey.from_string(bytes.fromhex(private_key_hex), curve=SECP256k1)
pubkey = sk.verifying_key.to_string()  # 64 字节 = X(32) + Y(32)，即非压缩公钥去掉 04 前缀
print("公钥（64 字节） :", pubkey.hex())

# 第二步：Keccak-256 哈希，取最后 20 字节就是地址
digest = eth_utils.keccak(pubkey)
address = digest[-20:]
print("Keccak-256 摘要:", digest.hex())
print("地址（全小写） :", "0x" + address.hex())

# 第三步：EIP-55 校验和大小写。对地址小写形式再算一次 Keccak，
# 摘要的每个 nibble >= 8，对应位置的字母就大写
addr_hex = address.hex()
hash_hex = eth_utils.keccak(addr_hex.encode("ascii")).hex()
checksummed = ""
for i, ch in enumerate(addr_hex):
    if ch.isdigit():
        checksummed += ch
    else:
        checksummed += ch.upper() if int(hash_hex[i], 16) >= 8 else ch
print("EIP-55 校验和地址:", "0x" + checksummed)

# 用官方库交叉验证我们手推的地址是否正确
from eth_account import Account
acct = Account.from_key(private_key_hex)
print("eth_account 官方库验证:", acct.address)
print("两者一致:", acct.address == "0x" + checksummed)
```

真实运行输出：

```text
公钥（64 字节） : 5b43ded3eb938c342df50a59688f9145e4b761ee1fe1f21b2d94298be9683c0dd0890d030e00b687527eb55a02d283d95ec1f13879d78cb2577340a29ed55438
Keccak-256 摘要: 8a892211360024364097c80019a6f32fa1ee7d489d23494a4adfed1dff26fab4
地址（全小写） : 0x19a6f32fa1ee7d489d23494a4adfed1dff26fab4
EIP-55 校验和地址: 0x19a6f32Fa1EE7D489d23494A4adfeD1dfF26Fab4
eth_account 官方库验证: 0x19a6f32Fa1EE7D489d23494A4adfeD1dfF26Fab4
两者一致: True
```

手推的 EIP-55 地址和官方库算出来的一样。地址里混着的大写字母，就是 EIP-55 的校验。可以去 [bip39 网站](https://iancoleman.io/bip39/ "bip39 网站") 输入一组测试用的助记词（别用真钱包的），对照各条链的派生路径，看 60 和 501 是怎么分开的。

## 总结

整条流程再串一遍：

1. 熵（128 bit 随机数）经过 SHA256 校验位、查 2048 词的词表，变成助记词（BIP39，2048 词 × 11 bit，本文演示用了 16 词 mini 词表）；
2. 助记词经过 PBKDF2（2048 轮，盐是 `mnemonic + passphrase`）变成 512 位种子；
3. 种子用 HMAC-SHA512 生成主密钥和主 chain code，然后沿 `m/purpose'/coin_type'/account'/change/address_index` 逐级 HD 派生（BIP32 定义算法，BIP44 定义路径语义），hardened 隔离账户，普通派生留给只读钱包；
4. 私钥经椭圆曲线乘法（乘以固定基点 G）得到公钥（secp256k1，正向秒算，反向无解）；
5. 公钥经 Keccak-256 取后 20 字节得地址，EIP-55 再用大小写加一层校验。

钱包软件从来没有保存过任何一个地址的私钥，它保存的只是那 12/24 个词，其余都是需要时现场算出来的。同一套助记词管多链，就是同一棵树上的不同分支。

代价是一旦助记词泄漏，所有分支上的私钥都保不住。想把密钥拆成多个分片保存（MPC 钱包），或者想了解私钥和地址在 DeFi（去中心化金融）的授权里怎么被使用，可以看下面几篇。

本文所有代码都在 Python 3.11 下真实运行过，完整脚本如有需要可以留言。下一篇打算讲交易签名与验证的细节：私钥拿到了，怎么给一笔交易签字，签出来的东西链上怎么验。

## 相关阅读

- [《Web3 的入口 - 区块链钱包》](https://lucifer.ren/blog/2025/02/16/web3-wallet/ "Web3 的入口 - 区块链钱包")：本文的直接前置，钱包与 Dapp（去中心化应用）的交互在那篇
- [《更加安全的区块链钱包：MPC 钱包》](https://lucifer.ren/blog/2025/03/05/web3-mpc/ "更加安全的区块链钱包：MPC 钱包")：单私钥的另一条出路，密钥拆分

- [《Web3 中的授权与撤销授权》](https://lucifer.ren/blog/2025/04/02/web3-approve/ "Web3 中的授权与撤销授权")：私钥怎么签名交易、地址在授权里的角色
- [《从零开始构建区块链》](https://lucifer.ren/blog/2024/11/22/web3-zero-to-one/ "《从零开始构建区块链》")：旧文里公钥直当地址的教学简化，本文补上真实推导

感谢大家的阅读，希望本文对大家有所帮助。
