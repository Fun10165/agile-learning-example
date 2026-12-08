# Anki 卡片正反例对照（9 字段契约 + P0 原子卡 / P1 串联卡）

本文件提供可直接照抄的卡片 JSON 正反例，所有正例均严格符合 `anki-open-template` 的 9 字段契约并通过 `scripts/lint_cards.py` 检查。

---

## 一、高质量正例（可直接照抄结构）

### 1. P0 硬卡点原子卡（`qa`：1 卡 1 判断，题干 ≤ 65 字，答案 ≤ 75 字，附换角度变体）

```json
{
  "id": "FV-P0-01",
  "type": "qa",
  "question": "[C99 restrict] 调用方违约传入重叠写区间，编译器会报错或插检查吗？",
  "options": "",
  "answer": "不报错也不插运行时检查，直接触发未定义行为（UB）。",
  "notes": "restrict 是程序员签给优化器的静态前置契约，用来换取零运行时开销的 SIMD 向量化；对比 Rust &mut 在编译期强制校验、编译器循环版本化则在运行时加分支判断。",
  "extra": {
    "priority": "p0",
    "tier": "block",
    "role": "pain_point",
    "variants": [
      "[C99 restrict] 实参重叠写入违背 restrict 契约时，编译器怎么处理？"
    ]
  },
  "tags": ["c99", "aliasing"]
}
```

### 2. P1 半生不熟串联卡（`mindmap` 树内挖空：把 3 个关联点打成 1 张低负荷卡）

适用场景：听懂了但还不够熟、拆成 3 张孤立小卡会增加复习负担的一组概念；`answer` 留空，把 `{{c1::...}}` 放进 `extra.mindmap` 节点内（全树 ≤ 10 节点，单节点 ≤ 48 字）。

```json
{
  "id": "DUAL-P1-01",
  "type": "mindmap",
  "question": "[对偶空间] 串起线性泛函、对偶基与转置算子的核心关系",
  "options": "",
  "answer": "",
  "notes": "对偶空间 V* 由 V 到标量域的线性泛函构成；对偶基由 Kronecker delta 唯一确定；线性映射 T: V→W 的转置自然反转方向映到 W*→V*。",
  "extra": {
    "priority": "p1",
    "tier": "fuzzy",
    "role": "consolidation",
    "mindmap": [
      {
        "text": "对偶空间 V*",
        "children": [
          {"text": "元素：{{c1::线性泛函}} V → F"},
          {"text": "对偶基条件：{{c2::e^i(e_j) = δ_ij}}"},
          {"text": "线性映射转置方向：{{c3::W* → V*}}"}
        ]
      }
    ]
  },
  "tags": ["linear-algebra", "dual-space"]
}
```

### 3. P1 因果链串联卡（多空 `fill`：线性步骤/因果链，总可见字数 ≤ 95 字）

```json
{
  "id": "TCP-P1-01",
  "type": "fill",
  "question": "[TCP 拥塞] 慢启动每 RTT 翻倍到 {{c1::ssthresh}}，随后进 {{c2::拥塞避免}} 线性增长，收到 {{c3::3个重复ACK}} 触发快速重传。",
  "options": "",
  "answer": "ssthresh||拥塞避免||3个重复ACK",
  "notes": "慢启动快速探底带宽，过阈值后改线性探测减缓拥塞抖动，重复 ACK 用来在超时前尽早感知单个丢包。",
  "extra": {
    "priority": "p1",
    "tier": "fuzzy",
    "role": "consolidation"
  },
  "tags": ["networking", "tcp"]
}
```

### 4. 原型期术语校准卡（`qa` 易混辨析 P0 + `mindmap` 术语集群串联 P1）

适用场景：原型搭建阶段集中校准出来的「日常直觉说法 ↔ 领域标准术语」与易混概念边界；语言与标准术语天然适合 Anki 间隔重复。

```json
{
  "id": "NET-P0-TERM-01",
  "type": "qa",
  "question": "[物理层·位同步] 接收端借信号边沿实现自同步，改的是晶振物理频率吗？",
  "options": "",
  "answer": "不改晶振频率，靠跳变沿重新对齐本地采样相位（常用 PLL 或高频过采样）。",
  "notes": "原型讨论中容易说成「改变/重置接收时钟」，易误以为在调晶振频率；规范术语是位同步（时钟恢复），允许偏移而不判错的范围称定时容限（±0.5 码元周期）。",
  "extra": {
    "priority": "p0",
    "tier": "block",
    "role": "terminology",
    "variants": [
      "[物理层·位同步] 单线无独立时钟线时，接收端具体校准的是什么量？"
    ]
  },
  "tags": ["networking", "physical-layer", "terminology"]
}
```

```json
{
  "id": "NET-P1-TERM-01",
  "type": "mindmap",
  "question": "[物理层自同步] 串起原型校准后的 4 个核心标准术语",
  "options": "",
  "answer": "",
  "notes": "把「连续 k 个平」「翻转」「连续 k 个平插翻转再删」「一个周期 n 槽发 n-1 位」一次性固化成教材与 408 标准术语。",
  "extra": {
    "priority": "p1",
    "tier": "fuzzy",
    "role": "terminology",
    "mindmap": [
      {
        "text": "单线自同步核心术语",
        "children": [
          {"text": "连续相同电平长度：{{c1::游程长度（Run Length）}}"},
          {"text": "高低电平切换边界：{{c2::电平跳变（跳变沿）}}"},
          {"text": "满 k 个连平插反相并删去：{{c3::比特填充与去填充}}"},
          {"text": "固定 m 位映到 n 码元：{{c4::块编码（mB/nB）}}"}
        ]
      }
    ]
  },
  "tags": ["networking", "physical-layer", "terminology"]
}
```

---

## 二、常见反模式（校验会直接报错或严重损害复习体验）

### 1. 小作文题干（违背最小信息原则）
- **坏例子**：`question: "在学习 C 语言形式化验证 v2 版本时，我们讨论了 ISO C 标准与 LLVM IR 在处理有符号整数溢出时的区别，其中 LLVM 引入了毒值（poison，即算术溢出后先标记再沿依赖传播），请问如果一个变量变成毒值后从未被使用，会发生什么？"`（108 字，复习时变成做阅读理解。）
- **改法**：删去背景与括号定义（移入 `notes`），正面压缩到 1–2 行：`[LLVM poison] 算术溢出产生毒值，但后续从未被消费，会触发全局 UB 吗？`

### 2. 三短一长 / 显然错的选择题（可被表层特征过拟合）
- **坏例子**：`options: "报错||崩溃||忽略||按 ISO C99 规定不插运行时检查并直接触发未定义行为从而允许编译器做激进向量化优化"`（看长度就能蒙对，且单选项远超 28 字上限。）
- **改法**：长句对比一律改用简短 `qa` 或 `fill`，选择题只留给各选项等长、有真实迷惑性的极短标签辨析。

### 3. 纯展示不挖空的导图卡（复习退化为被动浏览）
- **坏例子**：`type: "mindmap"`，节点全部是纯文本，没有任何 `{{c1::...}}` 挖空。
- **改法**：保留骨架节点作语境锚点，把真正需要主动提取的 2–4 个关键结论放进 `{{c1::...}}` 挖空槽。
