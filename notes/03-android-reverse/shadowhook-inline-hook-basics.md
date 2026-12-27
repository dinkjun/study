---
title: ShadowHook Native Inline Hook 原理、跳板与 shadowhook_init 初始化
category: 03-android-reverse
status: 🌱 学习中
companion_html: ../../projects/hydra-elf-loader/views/layer0_seqlock_and_overview.html
related_projects:
  - ../../projects/hydra-elf-loader/PROJECT_PROGRESS.md
updated: 2026-12-28
---

# ShadowHook Native Inline Hook 原理、跳板与 `shadowhook_init` 初始化

> **一句话本质**：ShadowHook 是字节跳动开源的 Android Native 内联 Hook 引擎；调用任何挂钩接口之前，必须先调 `shadowhook_init(mode, debuggable)` 初始化它的内存池、指令修复与跳板调度机制。

---

## 1. Inline Hook 物理内存动作（真实地址一步步演算）

假设 `libc.so` 里的 `__system_property_get` 加载在虚拟地址 **`0x7b400100`**，当我们挂载 `fake_property_get` 时，ShadowHook 在底层完成三件事：

```text
【挂载前】
App 调用 ──▶ 0x7b400100 [原函数前 16B 指令] ──▶ 0x7b400110 [原函数剩余指令]

【shadowhook_hook_func_addr(0x7b400100, fake_property_get, &real_property_get) 之后】
1. 开辟跳板 Trampoline (如 0x7b990000)：把原前 16B 指令搬进来，末尾补一条跳回 0x7b400110；
   同时把 0x7b990000 写进变量 real_property_get。
2. 原子改写入口 0x7b400100：把前 16B 替换成跳转桩（跳转到 fake_property_get）。
3. 运行时流向：
   App 调用 ──▶ 0x7b400100 ──(跳转桩)──▶ fake_property_get()
                                           ├─ 命中属性表 ──▶ 填假值直接 return
                                           └─ 未命中放行 ──▶ 调 real_property_get() (0x7b990000)
                                                               ──▶ 跑完原前 16B ──▶ 跳回 0x7b400110 继续执行
```

---

## 2. `shadowhook_init(SHADOWHOOK_MODE_SHARED, 1)` 参数与返回值拆解

函数原型：`int shadowhook_init(shadowhook_mode_t mode, bool debuggable);`

| 位置 | 实参 / 返回 | 真值与具体例子 |
| :--- | :--- | :--- |
| 第 1 参数 | `SHADOWHOOK_MODE_SHARED` | 数值为 **`0`（共享模式）**。假设 Loader 和 App 自带 SDK（或 Frida）**同时**要 Hook `fopen`（比如 `0x7b400800`）：选 `UNIQUE (1)` 独占模式时第二个挂钩会冲突失败；选 `SHARED (0)` 时引擎会维护代理链：`App ──▶ 钩子 A ──▶ 钩子 B ──▶ 原 fopen`，多方和平共存。 |
| 第 2 参数 | `1`（`debuggable = true`） | 开启调试能力。按本工程 `elf_loader_hydra_v1.c L1109–L1111` 实测注释，在这套 Android 16 系统上必须传 `1`，已安装的 Hook stub 桩才会正常生效。 |
| 返回值 | `int sh_ret` | **`0`** = 初始化成功；**`-1`** = 初始化失败（紧跟在 L1113 用 `shadowhook_get_init_errno()` 打印具体错误码，如 `0` OK、`2` 内存不足）。 |

### 下文 `install_hook_stage`（L1056–L1081）用到的两个挂钩接口

- **`shadowhook_hook_sym_name(lib, sym, fake, &orig)`**：按动态库名 + 导出符号名挂钩（常规 `H2/H3/H5/H6` 使用）。
- **`shadowhook_hook_func_addr(addr, fake, &orig)`**：直接按内存绝对地址挂钩（用于 `dlsym` 拿地址的 `H1/H1b`，以及无导出符号、靠 `ac_base + RVA偏移` 定位的 `H7` 内部函数）。

---

## 3. 🔗 逆向 & 改机实战锚点

- **在逆向分析（IDA / 内存排查）里长什么样**：
  - 64 位 ARM64 上，标准 16 字节绝对跳转桩特征为：
    ```asm
    LDR X17, #8       ; 把紧跟在后面的 8 字节目标地址读进临时寄存器 X17
    BR  X17           ; 直接跳转到 fake 函数
    .quad 0x...       ; fake 函数的 64 位真实地址
    ```
  - 这也是反检测模块常对 `libc.so` 或关键函数 `.text` 头部做 CRC 校验/比对磁盘文件的原因：入口 16 字节被改写成跳转桩就会露馅。
- **在系统改机 / AOSP 定制里怎么避坑**：
  - 多模块并存（如 Loader + 业务监测 SDK + Frida 动态调试）时优先使用 `SHADOWHOOK_MODE_SHARED`，降低同址挂钩冲突与崩溃概率。
  - 安装 `fopen`（H6）这类基础 I/O 钩子时务必像 `install_hook_stage(1)` 一样压轴安装，防止初始化阶段自身读取配置时误踩钩子。

---

## 4. ⚡ 我的理解轨迹 & 当初卡壳点（复习核心唤醒区）

- **最初状态**：第一次接触 `shadowhook_init`，几乎没听过 ShadowHook 引擎与 `SHARED` 模式概念。
- **当前状态**：`🌱 学习中`（已用 `0x7b400100 ➔ fake ➔ 0x7b990000 ➔ 0x7b400110` 具体地址与 `fopen` 双钩撞车例子拆透；待后续跟着读 `install_hook_stage(0)` 时再巩固升阶为 `🔨 已吃透`）。

---

## 5. 🎯 复习盲测题（先想答案再展开）

<details>
<summary><strong>自测 1：</strong> 假设原函数 `__system_property_get` 在 `0x7b400100`，挂完 Hook 后，全局变量 `real_property_get` 里存的还是 `0x7b400100` 吗？如果误调了 `0x7b400100` 会怎样？</summary>

**解析**：`real_property_get` 里存的是新开辟的**跳板地址**（例如 `0x7b990000`），里面保存了原入口前 16B 指令并跳回 `0x7b400110`。如果误调已经被改写的 `0x7b400100`，会再次跳进 `fake_property_get()` 引发无限递归爆栈崩溃。
</details>

<details>
<summary><strong>自测 2：</strong> 同样是初始化 ShadowHook，`SHADOWHOOK_MODE_SHARED` 和 `UNIQUE` 在什么真实场景下表现不同？</summary>

**解析**：当两个模块（例如 Loader 和 Frida/第三方 SDK）同时 Hook 同一个地址（如 `fopen` 的 `0x7b400800`）时，`UNIQUE` 独占模式会直接冲突失败，而 `SHARED` 共享模式会串起代理链让多个 Hook 顺序共存。
</details>

---

## 6. 为什么选 ShadowHook？主流方案与进阶无痕路线对比

### 当时选 ShadowHook 的四个硬理由

- **对比手写 Inline Hook**：自带 ARM64 指令重定位（解决入口前 16B 含 `ADRP` / `B` / `CBZ` 等 PC 相对寻址指令搬去跳板后跳飞崩溃的坑，对应 `elf_loader_hydra_v1.c L1459` 注释）、原子写入与 `SHARED` 多钩共存。
- **对比 Dobby**：Dobby 更新维护放缓，在 Android 15/16 新系统与同址多钩共存上的踩坑成本更高。
- **对比 Frida Native `Interceptor`**：Frida 动态库约 25MB、启动慢、特征显眼，无法满足 `JNI_OnLoad` 冷启动 `<1ms` 抢跑需求。
- **对比 PLT/GOT Hook（如 ByteHook）**：PLT/GOT 只拦跨库导出调用，拦不住 `libAntiCheat.so` 内部无导出符号的私有偏移（如 H7 的 `0x1EA84`、`0x1DE04`）。

### 三条更进阶 / 更无痕的演进路线

| 方案 | 改动位置 | 抗 `.text` CRC / 隐身能力 | 覆盖范围与短板 | 适用时机 |
| :--- | :--- | :--- | :--- | :--- |
| **ShadowHook（当前）** | 目标函数入口 16B 跳转桩 | 较弱（可被入口 CRC 扫出） | 导出函数 + 私有 RVA 偏移通杀，`<1ms` 快速迭代 | **验证与打通业务阶段**首选 |
| **AOSP / 内核源码下沉** | `lineage-23.2` 框架与内核 | **最强（App 内存 0 Hook 痕迹）** | 通杀公共通道（属性 / `Build` / `uname` / `build.prop` / `stat`）；重编周期长，管不到闭源 SO 内部逻辑（H7） | **公共通道规则定型后**终极落地 |
| **ByteHook（PLT/GOT）** | 调用方 `.so` 的 GOT 函数指针表 | 中强（不碰 `libc.so` 代码段字节） | 避开 `libc.so` 入口 CRC；拦不住 `svc` 直调与私有内部函数（H7） | 不想重编 ROM 又撞 `libc.so` CRC 时替换 H1–H6 |
| **内核 ARM64 HWBP + `seccomp`** | 硬件调试寄存器 / 系统调用过滤 | **极强（内存字节 0 修改）** | 专治私有 SO 定时自检 CRC；但硬件断点槽位极少（通常 4~6 个）、开发维护重 | 确实撞上 H7 私有 SO `.text` 自检时再上 |

> **工程选型口诀**：快速验证阶段稳用 ShadowHook；公共通道定型后下沉进 AOSP/内核；撞 `libc.so` CRC 时把 H1–H6 换成 ByteHook；撞私有 SO 自检 CRC 时再给 H7 上内核 HWBP。
