---
title: Bionic 属性 32 位 serial 序列锁与原子内存序（RELAXED vs RELEASE）
category: 04-device-mod-aosp
status: 🌱 学习中
companion_html: ../../projects/hydra-elf-loader/views/layer0_seqlock_and_overview.html
related_projects:
  - ../../projects/hydra-elf-loader/PROJECT_PROGRESS.md
updated: 2026-12-27
---

# Bionic 属性 32 位 `serial` 序列锁与原子内存序（`RELAXED` vs `RELEASE`）

> **一句话本质**：`prop_info.serial` 和手机硬件序列号 `ro.serialno` 毫无关系，它是 Android Bionic 给**每一条属性槽位**配的 **32 位「值长度 + 长属性标记 + 无锁写锁与版本号」三合一状态字**；而 `__ATOMIC_RELAXED` 管的是多线程内存顺序（只保证一次读完 4 字节不撕裂、不加额外乱序屏障），真正决定读 32 位宽度的部分是前面的类型 `uint_least32_t`。
>
> 🔬 **交互推演沙盘**：打开 [layer0_seqlock_and_overview.html](../../projects/hydra-elf-loader/views/layer0_seqlock_and_overview.html) 切到第 5 步，可手动改写 `serial` 十六进制数和新属性值，实时观察 32 位变化。

---

## 1. `p->serial` 32 位比特分工表

Android 多个 App 进程会同时只读映射 `/dev/__properties__` 共享内存并高频查询属性，为了省去重量级互斥锁，Bionic 把所有状态压缩进了开头的 4 字节 `serial` 中：

| 比特位 | 字段含义 | 规则与作用 |
| :--- | :--- | :--- |
| **`[31:24]`**（高 8 位） | 属性值字节长度 `len` | 方便读取端无需再调 `strlen` 直接知道值占多少字节（短属性 `< 92`） |
| **`[16]`**（`1U << 16`） | 长属性标记 `HYDRA_PROP_LONG_FLAG` | 为 `1` 表示该属性 `>= 92` 字节，值存放在共享内存别处偏移里（L453 安全跳过） |
| **`[23:0]`**（低 24 位） | 序列锁计数器 `counter` | **Bit 0 为奇数（1）** = `init` 正在改写，读进程自旋等待；**Bit 0 为偶数（0）** = 数据稳定可读态 |

### 真实数值一步步演算：把 `"Pixel 9"` 改成 `"Xiaomi 15"`

假设手机开机后，`ro.product.model` 槽位里原本存着 `"Pixel 9"`（7 个字符），它的 4 字节 `p->serial` 真实十六进制值是 **`0x07000004`**：

- 高 8 位 **`07`**：`"Pixel 9"` 的字节长度 `7`；
- 中间 **`00`**：Bit 16（`0x00010000`）是 `0`，代表普通短属性；
- 末尾 **`04`**：版本号 `4`（偶数，代表当前数据稳定可读）。

对比两条修改路径的数字跳变：

1. **系统 `init` 原生写法（分两拍）**：写前先 `+1` 变成 **`0x07000005`**（末尾奇数，其他读进程看到 `5` 就在门外等）➔ 写入 `"Xiaomi 15\0"`（长度 `9`）➔ 再 `+1` 并填新长度变成 **`0x09000006`**（末尾偶数，放行读取）。
2. **`resetprop_patch_property`（L452–L461）逐行算出来的值**：
   - **L452**：读出 `serial = 0x07000004`；
   - **L453**：检查 `0x07000004 & 0x00010000 == 0`（短属性，放行）；
   - **L458**：`memcpy` 把 `"Xiaomi 15\0"`（`len = 9`）写入 `p->value`；
   - **L459**：`counter = (0x07000004 + 2U) & 0x00ffffffU` ➔ 算得 **`0x000006`**（跳过奇数 `5`，直落下一个偶数 `6`）；
   - **L460**：`new_serial = (9 << 24) | 0x000006` ➔ 拼成 **`0x09000006`**；
   - **L461**：把 **`0x09000006`** 以 `__ATOMIC_RELEASE` 写回 `p->serial`。

### 为什么 L459 写回时用 `serial + 2U`，绝不写 `serial + 1`？

- `init` 原生写属性分两拍：写前先 `+1`（变奇数锁住读端）➔ 写完新字符串 ➔ 再 `+1`（变偶数解锁并让版本号增大）。
- `resetprop_patch_property` 在当前进程页内一次性 `memcpy` 完值后直接 **`counter = (serial + 2U) & 0x00ffffffU;`**：既让版本号变大（`4 ➔ 6`，通知 Bionic 读缓存失效重读新值），又让最低位始终保持**偶数稳定态**，杜绝读线程永久卡死自旋。

---

## 2. `__atomic_load_n`（L452）vs `__atomic_store_n`（L461）

```c
uint_least32_t serial = __atomic_load_n(&p->serial, __ATOMIC_RELAXED); // L452
...
memcpy(p->value, value, len + 1);                                      // L458
uint_least32_t counter = (serial + 2U) & 0x00ffffffU;                  // L459
uint_least32_t new_serial = ((uint_least32_t)len << 24) | counter;     // L460
__atomic_store_n(&p->serial, new_serial, __ATOMIC_RELEASE);            // L461
```

| 参数维度 | L452 `__ATOMIC_RELAXED`（读） | L461 `__ATOMIC_RELEASE`（写） |
| :--- | :--- | :--- |
| 数据宽度 | 由 `uint_least32_t` 决定（32 位 / 4 字节） | 由 `uint_least32_t` 决定（32 位 / 4 字节） |
| 原子性 | 保证 4 字节一次读完，绝不读出写了一半的撕裂值 | 保证新 `serial` 一次性完整落入内存 |
| CPU 乱序屏障 | **宽松无额外屏障**：这里只是先偷看一眼版本号和 Bit 16，开销最低 | **单向发布屏障**：硬性禁止编译器/CPU 把 L458 的 `memcpy` 挪到 L461 之后执行，确保其他核看到新 `serial` 时新字符串一定已就绪 |

### 双核实景反例：L461 偷懒写成 `__ATOMIC_RELAXED` 会发生什么？

假设 CPU **核心 1** 正在把 `"Pixel 9"` 改成 `"Xiaomi 15"`，同一微秒 **核心 2** 正在读取 `ro.product.model`：

- **若 L461 错写成 `__ATOMIC_RELAXED`**：核心 1 为了提速，完全可能先发出 `p->serial = 0x09000006`（新偶数版本号提前生效），再分批刷出 `"Xiaomi 15\0"`；此时核心 2 看到 `0x09000006` 以为数据已经写完，冲进去一读，可能正好抓到前 4 个新字节和后 4 个旧字节拼成的半截缝合串 **`"Xiaoel 9"`**。
- **L461 加上 `__ATOMIC_RELEASE` 闸门**：硬件强制保证核心 1 的 `"Xiaomi 15\0"` 全部落定并对外可见之后，才允许核心 2 看到 `0x09000006`。

---

## 3. 🔗 逆向 & 改机实战锚点

- **在逆向分析（IDA / ARM64 汇编）里长什么样**：
  - `__ATOMIC_RELEASE` 写入在 ARM64 上通常编译为 **`STLR`**（Store-Release）指令，配对读取端 `__ATOMIC_ACQUIRE` 编译为 **`LDAR`**（Load-Acquire）指令；在反编译 Bionic 或自研无锁日志库时，看到「循环读奇偶位 + `LDAR`」即可秒认无锁序列锁（Seqlock）。
- **在系统改机 / AOSP 定制里怎么避坑**：
  - 直改 `/dev/__properties__` 共享内存只改 `p->value` 忘更新 `p->serial` 时，上层 Bionic 缓存机制会误判“属性未变”继续返回旧值或旧长度；而错写成 `+1` 会把槽位打进奇数“写入中”态导致调用方线程死锁卡顿。

---

## 4. ⚡ 我的理解轨迹 & 当初卡壳点（复习核心唤醒区）

- **最初卡壳点**：第一次听说安卓属性槽位里还自带 `serial` 序列号（容易与硬件序列号 `ro.serialno` 混淆）；把 `__ATOMIC_RELAXED` 误猜成“本次只读取 32 位数字”。
- **当前状态**：`🌱 学习中`（刚拆解完 `serial` 三合一结构与 `RELAXED`/`RELEASE` 区别，待后续接着读完 L453–L461 后一起巩固升阶为 `🔨 已吃透`）。

---

## 5. 🎯 复习盲测题（先想答案再展开）

<details>
<summary><strong>自测 1：</strong> 如果把 L459 的 `serial + 2U` 不小心改成 `serial + 1U`，其他线程去读这条属性时会发生什么现象？</summary>

**解析**：原 `serial` 正常是偶数，`+1` 后最低位 Bit 0 变成 **1（奇数写入中态）**，导致 Bionic 读线程误以为正有人在写属性而卡死在自旋等待循环里。
</details>

<details>
<summary><strong>自测 2：</strong> 既然 L452 读取时用了 `__ATOMIC_RELAXED`，为什么 L461 写回时却必须换成 `__ATOMIC_RELEASE`？</summary>

**解析**：CPU 和编译器为了提速会重排没有依赖关系的指令。若 L461 也用 `RELAXED`，可能出现“新 `serial` 已经写出去，但 L458 的 `memcpy` 新字符串还没刷完”，导致别的线程提前读到半新半旧的脏字符串。`__ATOMIC_RELEASE` 相当于一道闸门，强制 L458 全部完成后才允许把新 `serial` 发布出去。
</details>
