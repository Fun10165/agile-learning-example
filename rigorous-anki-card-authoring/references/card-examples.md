# Anki 卡片示例：同一判断换问法，不同判断分开练

卡片的九个内容字段与原生 `tags` 标签分开。下列正例可以逐个用 `scripts/lint_cards.py` 检查格式；它们分属不同主题，不能代替完整课程的覆盖检查。反例只用于比较，不要导入。

优先级写成原生标签 `priority::p0_misconception`（已确认的误解）、`priority::p1_exam_core`（必考）、`priority::p2_union`（其余范围）、`priority::p3_extension`（拓展）。`extra.priority` 如有填写，也用相同的完整名称，不用 `p0` 或 `p1`。每张 P0 卡至少 3 个不同检索组合；一批中 P0 与 P1 合计达到 8 张时，其中至少 80% 要有 2 个或更多检索组合。完整约束见[制卡规程](../SKILL.md)。

---

## 一、正例与拆分示范

### 1. 纠正一个错误前提（P0 问答卡）

这里假设学习者已明确把「指针值相等」当成了违反 `restrict` 的充分条件。核对的是执行期间的实际访问，主卡和两个变体共用一个判断。题干不超过 65 字，答案不超过 75 字。编译器可以给出诊断，语言本身不要求一定诊断或插入检查。

```json
{
  "id": "FV-P0-01",
  "type": "qa",
  "question": "[C99 restrict] 函数仅通过两个独立的 restrict 形参读取同一整数，没人修改它。为何不违约？",
  "options": "",
  "answer": "该对象没有被修改。只读时，两个形参指向同一对象本身不会违反 restrict 的访问约束。",
  "notes": "比较同一次调用中对同一整数的实际访问。若通过其中一个形参修改，又通过另一个独立形参读取，违反约束会导致未定义行为。",
  "extra": {
    "tier": "block",
    "role": "pain_point",
    "variants": [
      {
        "question": "[C99 restrict] 同一次调用中，两个独立的 restrict 形参分别写、读同一整数，结果如何？",
        "answer": "该整数被修改，又通过另一条独立的访问路径读取，违反 restrict 约束，行为未定义。"
      },
      {
        "question": "[C99 restrict] 两个独立形参指向同一对象，函数只经其中一个读写。为什么仅凭地址相同不能判违约？",
        "answer": "另一个形参未用于访问该对象。要检查写入期间的实际访问路径，不能仅比较地址。"
      }
    ]
  },
  "tags": ["c99", "aliasing", "priority::p0_misconception"]
}
```

### 2. 必考内容拆分（P1）：一张思维导图也可以只问一件事

**拆分前（反例）**：旧示例 `DUAL-P1-01` 把 3 个可以独立答对或答错的判断塞进同一张 `mindmap`：

- 对偶空间 V* 的元素是线性泛函 V → F；
- 对偶基条件 e^i(e_j) = δ_ij；
- 线性映射 T: V→W 的转置方向 W* → V*。

三个挖空对应三个独立事实，可以一对一错；一张卡只有一个 FSRS 记忆稳定性，答对其中一个、忘掉另一个时薄弱项会被掩盖，违反最小信息原则和单记忆痕迹边界，因此不再作为正例。导图全树 ≤ 10 节点，单节点 ≤ 48 字，且至少要有 1 处挖空。

**拆分后（正例）**：每张卡只考一个判断，必要背景放进 `notes`。

```json
{
  "id": "DUAL-P1-01",
  "type": "mindmap",
  "question": "[对偶空间] 对偶空间 V* 由什么元素构成？",
  "options": "",
  "answer": "",
  "notes": "对偶空间 V* 由 V 到标量域的线性泛函构成。",
  "extra": {
    "tier": "fuzzy",
    "role": "consolidation",
    "mindmap": [
      {
        "text": "对偶空间 V*",
        "children": [
          {"text": "元素：{{c1::线性泛函}} V → F"}
        ]
      }
    ]
  },
  "tags": ["linear-algebra", "dual-space", "priority::p1_exam_core"]
}
```

```json
{
  "id": "DUAL-P1-02",
  "type": "qa",
  "question": "[对偶空间] 对偶基 $e^i$ 在基向量 $e_j$ 上的取值 $e^i(e_j)$ 等于什么？",
  "options": "",
  "answer": "$\\delta_{ij}$（Kronecker delta）",
  "notes": "对偶基由 Kronecker delta 唯一确定：基向量 $e_j$ 经对偶基向量 $e^i$ 作用得到 $\\delta_{ij}$。",
  "extra": {
    "tier": "fuzzy",
    "role": "consolidation"
  },
  "tags": ["linear-algebra", "dual-space", "priority::p1_exam_core"]
}
```

```json
{
  "id": "DUAL-P1-03",
  "type": "qa",
  "question": "[对偶空间] 线性映射 $T: V \\to W$ 的转置 $T^*$ 方向是什么？",
  "options": "",
  "answer": "$W^* \\to V^*$（方向反转）",
  "notes": "线性映射 T: V→W 的转置自然反转方向，映到 W*→V*。",
  "extra": {
    "tier": "fuzzy",
    "role": "consolidation"
  },
  "tags": ["linear-algebra", "dual-space", "priority::p1_exam_core"]
}
```

### 3. P1 因果链原子卡与拆分对照（`fill` / `qa`）

**拆分前（反例）**：旧示例 `TCP-P1-01` 用一条多空 `fill` 同时考「慢启动每 RTT 翻倍到 `ssthresh`」「随后进入拥塞避免并线性增长」「收到 3 个重复 ACK 触发快速重传」。旧备注是：「慢启动快速探底带宽，过阈值后改线性探测减缓拥塞抖动，重复 ACK 用来在超时前尽早感知单个丢包。」这些内容虽然按顺序写在一条因果叙述里，但三个空是三个可以独立计分的判断，学习者可能答对其中两个、忘掉另一个，应拆成 3 张单判断卡；旧版的多空长句只作为反例保留。

**拆分后（正例）**：

```json
{
  "id": "TCP-P1-01",
  "type": "fill",
  "question": "[TCP 拥塞] 慢启动窗口每 RTT 翻倍，增长到 {{c1::ssthresh}} 后转入线性增长。",
  "options": "",
  "answer": "ssthresh",
  "notes": "慢启动快速探底带宽，增长到 ssthresh 后改线性探测，减缓拥塞抖动。",
  "extra": {
    "tier": "fuzzy",
    "role": "consolidation"
  },
  "tags": ["networking", "tcp", "priority::p1_exam_core"]
}
```

```json
{
  "id": "TCP-P1-02",
  "type": "fill",
  "question": "[TCP 拥塞] 窗口超过 ssthresh 后进入 {{c1::拥塞避免}}，每 RTT 线性增长。",
  "options": "",
  "answer": "拥塞避免",
  "notes": "超过慢启动阈值后改线性探测，减缓拥塞抖动；重复 ACK 用来在超时前尽早感知单个丢包。",
  "extra": {
    "tier": "fuzzy",
    "role": "consolidation"
  },
  "tags": ["networking", "tcp", "priority::p1_exam_core"]
}
```

```json
{
  "id": "TCP-P1-03",
  "type": "qa",
  "question": "[TCP 拥塞] 收到几个重复 ACK 会触发快速重传？",
  "options": "",
  "answer": "3 个重复 ACK。",
  "notes": "重复 ACK 用来在超时前尽早感知单个丢包。",
  "extra": {
    "tier": "fuzzy",
    "role": "consolidation"
  },
  "tags": ["networking", "tcp", "priority::p1_exam_core"]
}
```

### 4. 术语校准 P0 辨析卡（`qa`：易混术语对，至少 3 个不同检索组合）

适用场景：集中校准出来的「日常直觉说法 ↔ 领域标准术语」与易混概念边界；语言与标准术语天然适合 Anki 间隔重复。旧例中的位同步辨析保留，改为通用表述，并补齐 3 个检索组合。

```json
{
  "id": "NET-P0-TERM-01",
  "type": "qa",
  "question": "[物理层·位同步] 接收端借信号边沿实现自同步，改的是晶振物理频率吗？",
  "options": "",
  "answer": "不改晶振频率，靠跳变沿重新对齐本地采样相位（常用 PLL 或高频过采样）。",
  "notes": "口语中容易说成「改变/重置接收时钟」，易误以为在调晶振频率；规范术语是位同步（时钟恢复），允许偏移而不判错的范围称定时容限（±0.5 码元周期）。",
  "extra": {
    "tier": "block",
    "role": "terminology",
    "variants": [
      {
        "question": "[物理层·位同步] 接收端本地采样相位偏移时，靠什么机制对齐到发送端节拍？",
        "answer": "靠信号跳变沿重新对齐采样相位（常用 PLL 或高频过采样），晶振频率不变。"
      },
      {
        "question": "[物理层·位同步] 接收端做位同步时，调整的是晶振频率还是采样相位？",
        "answer": "采样相位，晶振频率保持不变。"
      }
    ]
  },
  "tags": ["networking", "physical-layer", "terminology", "priority::p0_misconception"]
}
```

### 5. 术语校准 P1 原子卡与拆分对照

**拆分前（反例）**：旧示例 `NET-P1-TERM-01` 把 4 个独立术语放进同一张 `mindmap` 的 4 个挖空：游程长度（Run Length）、电平跳变（跳变沿）、比特填充与去填充、块编码（mB/nB）。旧备注把「连续 k 个平」「翻转」「连续 k 个平插翻转再删」「一个周期 n 槽发 n-1 位」一次性放进同一张卡。四个术语可以独立遗忘，应拆成 4 张原子卡；旧版建议的「2–4 个关键结论」只是旧案例，不是固定数量。

**拆分后（正例）**：

```json
{
  "id": "NET-P1-TERM-01",
  "type": "qa",
  "question": "[物理层·自同步] 连续相同电平的长度在标准术语中叫什么？",
  "options": "",
  "answer": "游程长度（Run Length）",
  "notes": "连续相同电平的长度称游程长度；口语里的「连续 k 个平」就是在描述游程。",
  "extra": {
    "tier": "fuzzy",
    "role": "terminology"
  },
  "tags": ["networking", "physical-layer", "terminology", "priority::p1_exam_core"]
}
```

```json
{
  "id": "NET-P1-TERM-02",
  "type": "qa",
  "question": "[物理层·自同步] 高低电平切换的边界在标准术语中叫什么？",
  "options": "",
  "answer": "电平跳变（跳变沿）",
  "notes": "高低电平切换的边界称电平跳变，也常叫跳变沿；接收端靠跳变沿重新对齐采样相位。",
  "extra": {
    "tier": "fuzzy",
    "role": "terminology"
  },
  "tags": ["networking", "physical-layer", "terminology", "priority::p1_exam_core"]
}
```

```json
{
  "id": "NET-P1-TERM-03",
  "type": "fill",
  "question": "[物理层·自同步] 满 k 个连平时插入反相脉冲并删去，这套方法叫 {{c1::比特填充与去填充}}。",
  "options": "",
  "answer": "比特填充与去填充",
  "notes": "连续 k 个平插翻转，接收端再删去，用来保证足够的跳变沿供同步。",
  "extra": {
    "tier": "fuzzy",
    "role": "terminology"
  },
  "tags": ["networking", "physical-layer", "terminology", "priority::p1_exam_core"]
}
```

```json
{
  "id": "NET-P1-TERM-04",
  "type": "qa",
  "question": "[物理层·自同步] 把固定 m 位映射为 n 个码元的方法统称为什么？",
  "options": "",
  "answer": "块编码（mB/nB）",
  "notes": "块编码（mB/nB）把固定 m 位映射到 n 个码元。",
  "extra": {
    "tier": "fuzzy",
    "role": "terminology"
  },
  "tags": ["networking", "physical-layer", "terminology", "priority::p1_exam_core"]
}
```

---

## 二、常见反模式（校验会直接报错或严重损害复习体验）

### 1. 小作文题干（违背最小信息原则）
- **坏例子**：`question: "在学习 C 语言形式化验证 v2 版本时，讨论了 ISO C 标准与 LLVM IR 在处理有符号整数溢出时的区别，其中 LLVM 引入了毒值（poison，即算术溢出后先标记再沿依赖传播），请问如果一个变量变成毒值后从未被使用，会发生什么？"`（108 字，复习时变成做阅读理解。）
- **改法**：删去背景与括号定义（移入 `notes`），正面压缩到 1–2 行：`[LLVM poison] 算术溢出产生毒值，但后续从未被消费，会触发全局 UB 吗？`

### 2. 三短一长 / 显然错的选择题（可被表层特征过拟合）
- **坏例子**：`options: "报错||崩溃||忽略||按 ISO C99 规定不插运行时检查并直接触发未定义行为从而允许编译器做激进向量化优化"`（看长度就能蒙对，且单选项远超 28 字上限。）
- **改法**：长句对比一律改用简短 `qa` 或 `fill`，选择题只留给各选项等长、有真实迷惑性的极短标签辨析。

### 3. 纯展示不挖空的导图卡（复习退化为被动浏览）
- **坏例子**：`type: "mindmap"`，节点全部是纯文本，没有任何 `{{c1::...}}` 挖空。
- **改法**：保留骨架节点作语境锚点，只为同一个判断留出挖空槽（1 个，或同一判断的不同角度均可）；旧版建议的「2–4 个关键结论」只是旧案例，不是固定数量。需要独立回忆的多个事实应拆成独立卡，不要把多个独立结论塞进一张导图。

### 4. 多事实打包成一张卡（违背最小信息与单记忆痕迹边界）
- **坏例子**：把多个独立判断塞进多空 `fill` 或多空 `mindmap`（见上文 `TCP-P1-01`、`DUAL-P1-01`、`NET-P1-TERM-01` 的拆分前对照）；或 P0 卡只给 1 个变体（总共 2 个检索组合）；或优先级写 `extra.priority: "p0"` / `"p1"` 短名、缺 `priority::...` 全名标签。
- **改法**：一个可独立失败或独立答对的事实、一步推断放一张卡；P0 卡补齐至少 3 个不同检索组合；优先级写完整标签 `priority::p0_misconception` 等全名。需要多角度巩固同一个判断时，用 `extra.variants` 换检索路径，而不是塞入独立子事实。
