---
title: Android 五层同源设备画像与原生下沉架构总图
category: 04-device-mod-aosp
status: 🌱 学习中
companion_html: ./views/five-layer-architecture-board.html
related_projects:
  - ../../projects/hydra-elf-loader/PROJECT_PROGRESS.md
updated: 2026-12-28
---

# Android 五层同源设备画像与原生下沉架构总图

> **一句话本质**：Android 设备特征横跨五层，单一用户态 Hook 或单一内核插件都会留下盲区；长期最稳妥、跨层最自洽的工程方案是**「同平台硬件底座 + 代码下沉进 LineageOS 23.2 原生 L1–L3 层 + 单一 `DeviceProfile` 真值源热切换 + 五层自动一致性审计」**，并清醒划清 L5 硬件信任根边界。
>
> 📊 **交互透视板**：[点击打开五层同源架构交互透视板](./views/five-layer-architecture-board.html)（含四流派 7 项实测模拟器、跨层撕裂对账沙盘与演进阶段量化对比，支持全屏幕容器查询自适应）。

---

## 1. 全景分层架构图

```mermaid
flowchart TD
  SSOT["单一真值源 DeviceProfile Manifest (同平台真机采集)"]
  SSOT --> L1["L1 · Java / Framework (Zygote 初始化 Build.*, http.agent, Settings)"]
  SSOT --> L2["L2 · Native / Bionic (按进程作用域映射独立 /dev/__properties__ 视图)"]
  SSOT --> L3["L3 · Linux 内核 / VFS (按 UID 虚拟化 uname, /proc, /sys, stat, openat)"]
  L4["L4 · 硬件驱动 / HAL (同代同平台真机天然对齐 GPU, CPU, 传感器)"]
  L5["L5 · TEE / StrongBox (硬件熔丝私钥签名 Key Attestation · 物理红线)"]
  L1 --> AUDIT["五层自动一致性审计器 EnvConsistencyAuditor"]
  L2 --> AUDIT
  L3 --> AUDIT
  L4 --> AUDIT
  L5 -.-> AUDIT
```

---

## 2. 五层职责与四流派方案对比

| 层级 | 核心通道示例 | 纯 ShadowHook（EL0） | 纯 KPM（EL1） | 跨芯片硬编 ROM（反例） | **同平台 + 原生下沉 + 热切（终极）** |
| :--- | :--- | :---: | :---: | :---: | :---: |
| **L1 Java / Framework** | `Build.*`、`http.agent`、`Settings` | 需 JNI 反射抢跑 | 管不到纯内存静态缓存 | 可对齐 | **Zygote 原生初始化，零竞态** |
| **L2 Native / Bionic** | `__system_property_*`、`/dev/__properties__` | 改 `libc.so` 前 16B，有 CRC 风险 | 直读 mmap 页不进内核 | 可对齐 | **独立只读属性视图，`libc` 0 改动** |
| **L3 Linux 内核 / VFS** | 内联 `svc #0`、`/proc/*`、`/sys/*`、`stat` | 拦不住手写 `svc #0` | **稳拦（App 0 注入）** | 可对齐 | **内核作用域分支，稳拦且无外挂补丁特征** |
| **L4 硬件驱动 / HAL** | OpenGL/Vulkan、CPU 频点、传感器底噪 | 依赖宿主硬件 | 依赖宿主硬件 | **跨芯片严重冲突** | **同代同平台硬件底座天然对齐** |
| **L5 TEE / 信任根** | Key Attestation、StrongBox、Verified Boot | 物理隔离不可改 | 物理隔离不可改 | 物理隔离不可改 | **显式记录为硬件密码学物理红线** |

---

## 3. 具体示例：单一真值源怎么杜绝跨层撕裂

以目标画像 `Xiaomi 15 / Android 15 (SDK 35)` 为例，所有层均由同一份 `DeviceProfile` 生成并通过 `EnvConsistencyAuditor` 五通道交叉对账：

- **L1 Java**：`Build.MODEL = "Xiaomi 15"`、`Build.VERSION.SDK_INT = 35`、`http.agent` 含 `Android 15; Xiaomi 15`；
- **L2 Bionic**：`__system_property_get("ro.product.model")` 返回 `"Xiaomi 15"`（共享内存视图与 API 数值相同）；
- **L3 `svc #0` & VFS**：`uname()`、`svc #0 (__NR_uname)`、`/proc/version` 统一返回 `"6.6-android15-official"`；`stat("/system/build.prop")` 返回字节数与该文件内容长度完全吻合（例如 `6420 B`）；
- **L4 硬件**：同代同平台宿主真机提供原生 `Adreno (TM) 830` 驱动能力与一致的编解码/传感器特征；
- **一旦某处手工漏改**（如 `http.agent` 残留 `Android 16` 或 `/proc/version` 遗留 `lineage`），自动对账器会当场标红报出撕裂点。

---

## 4. `elf_loader_hydra_v1.c` ➔ `lineage-23.2` 分批演进路线

| 现有 Loader 模块 | 下沉去向 | 演进收益 |
| :--- | :--- | :--- |
| **H4 + H8**（JNI 反射改 `Build.*`、`http.agent`） | **L1** Zygote `fork` 后原生初始化 | 消灭运行时反射与时序竞态 |
| **H1 + H1b + Layer 0**（属性 Hook + 强改共享页） | **L2** `PropertyService` / Bionic 独立只读属性视图 | `libc.so` 机器码 0 改动、100% 免疫入口 CRC |
| **H2**（`popen("getprop")` 掉包） | 随 L2/L3 同源生效后自然退役 | 无需文件替身与管道兼容处理 |
| **H3**（`uname` 内核串）+ **H5**（`stat`）+ **H6**（`fopen`） | **L3** 内核 syscall / VFS 按 UID 作用域虚拟化 | App 内存 0 注入，全面封死 `svc #0` 直调绕过 |
| **H7**（`libAntiCheat.so` 私有偏移） | 按需保留极简调试手段或内核 HWBP | 仅在目标私有逻辑确需观察时启用 |

> **关键工程原则**：① **先验证再下沉**——继续吃透现有 `elf_loader_hydra_v1.c` 并把真实业务涉及的字段清单跑全收敛，再按「L1 ➔ L2 ➔ L3」分批迁入 ROM；② **代码进 ROM、配置保热切**——通用作用域逻辑一次性编稳，机型画像数据保留外部热切换接口，免去每次换配置重编 `boot.img`。

---

## 5. ⚡ 架构演进思考轨迹 & 当初卡壳点

- **思考起点**：从 `shadowhook_init` 与 KPM 的对比出发，追问不设时间和成本限制时工程上最完善的方案形态。
- **核心认知升级**：跳出“找一个最强 Hook 框架”的单点思维，转向**「同平台硬件底座（L4）+ 单一真值源（SSOT）+ 原生系统分层下沉（L1–L3）+ 诚实面对密码学边界（L5）」**的系统工程全局视角。
- **当前状态**：`🌱 学习中`（总图与交互透视板已沉淀，后续每推进一层 `lineage-23.2` 源码下沉时同步增量更新本卡片）。

---

## 6. 🎯 复习盲测题（先想答案再展开）

<details>
<summary><strong>自测 1：</strong> 既然可以直接把所有机型参数硬编码进 LineageOS 23.2 内核与 Framework，为什么架构总图依然强调把机型配置数据抽离出来做“热切换”？</summary>

**解析**：硬编码虽然无注入痕迹，但每换一套真机画像都要重新编译并刷写 `system`/`boot` 镜像，验证效率极低。把「按 UID 作用域查表返回」的通用代码编稳进 ROM、把具体的 `DeviceProfile` 数据外置热加载，才能兼得零注入痕迹与秒级切配置。
</details>

<details>
<summary><strong>自测 2：</strong> 即使完成了 L1–L3 原生下沉，为什么依然建议优先选择同芯片家族的宿主真机做底座？</summary>

**解析**：L4 的 OpenGL/Vulkan 渲染器驱动特征、硬件编解码列表、CPU 拓扑频点与传感器物理底噪直接源于物理芯片，软件层强行伪装极易引发跨层性能与能力矛盾。
</details>

<details>
<summary><strong>自测 3：</strong> 同样是“改系统底层”，为什么 L5 的硬件 Key Attestation / StrongBox 被标为软件方案的物理红线？</summary>

**解析**：硬件证明证书由芯片出厂固化在 TEE / 安全芯片内的私钥直接签名，内部编码了 Bootloader 锁定态与 `vbmeta` 度量值。只要解锁 BL 并运行自定义镜像，软件层（ShadowHook、KPM 或自编 ROM）无法获取该熔丝私钥签发伪造证明链。
</details>
