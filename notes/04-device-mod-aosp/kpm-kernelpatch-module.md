---
title: KPM（KernelPatch Module）内核态动态改机插件原理与边界
category: 04-device-mod-aosp
status: 🌱 学习中
companion_html: null
related_projects:
  - ../../projects/hydra-elf-loader/PROJECT_PROGRESS.md
updated: 2026-12-28
---

# KPM（KernelPatch Module）内核态动态改机插件原理与边界

> **一句话本质**：KPM（APatch / KernelPatch 生态下的 `.kpm` 模块）是直接跑在 **Linux 内核态（EL1）里的热插拔插件**——相当于**「内核版 ShadowHook」**，无需重编整份内核镜像即可在运行期动态挂钩系统调用与内核函数。

---

## 1. 拿真实场景对比：EL0 用户态 ShadowHook vs EL1 内核态 KPM

假设目标 App（进程 **`uid == 10245`**）要获取内核版本，或者直接手写 ARM64 汇编 **`svc #0`**（系统调用号 `__NR_uname` / `__NR_openat`）绕过 `libc.so` 读 `/system/build.prop`：

| 对比维度 | ShadowHook（用户态 EL0） | KPM `.kpm`（内核态 EL1） | 直接改 LineageOS 内核源码 |
| :--- | :--- | :--- | :--- |
| 运行位置 | 注入目标 App 进程内存空间 | 驻留 Linux 内核空间 | 编译进 `boot.img` 内核本体 |
| 挂钩目标例子 | `libc.so` 的 `uname` / `fopen` / `stat` | 内核入口 `__arm64_sys_newuname`、`do_sys_openat2`、`vfs_statx` | 直接修改内核 C 源码分支 |
| 能否拦住手写 `svc #0` 直调 | **拦不住**（`svc` 直接跳过 `libc.so` 进内核） | **稳拦**（只要进内核都会踩到，当场判 `current->cred->uid == 10245` 按包掉包） | **稳拦** |
| App 内存 / `maps` 痕迹 | 有 16B 跳转桩与 `.so` 映射 | **App 内存 0 注入、`/proc/self/maps` 0 痕迹** | **App 内存 0 注入、0 痕迹** |
| 开发迭代与适用设备 | 编 `.so` 秒推即试；无需内核补丁 | **热加载/热卸载 `.kpm`，免重编内核**；原厂官方 GKI 机打 KernelPatch 也能用 | 每次改动需重编刷写 `boot.img`，需有完整 ROM 源码 |

---

## 2. KPM 的核心能力与硬边界

- **擅长覆盖（一切“必须进内核”的通道）**：
  - 系统调用与文件节点：`openat`、`stat`、`readlink`、`uname`、`ioctl`、`/proc/*` 与 `/sys/*`；
  - 进程 / 挂载点 / 端口隐身与 UID 级按应用精准分流。
- **单靠 KPM 管不到的盲区（纯用户态逻辑）**：
  - 像 **H4/H8（Zygote 预缓存的 Java `Build.*` 静态字段与 `http.agent`）**、**H7（`libAntiCheat.so` 内部纯内存拼接 JSON `sub_1DE04`）** 这类根本不触发系统调用的用户态动作，仍需用户态注入 / Hook 配合处理。
- **内核态高风险与对抗现状**：
  - 用户态 ShadowHook 写错一个空指针顶多闪退单个 App；`.kpm` 跑在 EL1 内核态，写错一个空指针就会直接引发 **Kernel Panic 整机重启**。
  - 随着风控演进，APatch / KernelPatch 自身（如 supercall 接口、内核代码段完整性）也处于持续的攻防检测对抗中。

---

## 3. 🔗 逆向 & 改机实战锚点

- **和已有项目的配合方式**：在实际高端改机架构里，常见组合拳是 **「KPM / 定制内核」接管 `svc`/文件/`/proc`/`uname` 等底层系统通道** + **轻量用户态或框架层补齐 `Build.*` 等纯内存静态缓存**，把 App 侧注入面积压到最小。
- **识别 `svc #0` 绕过思路**：当逆向分析发现风控 `.so` 里出现内联汇编 `MOV X8, #160; SVC #0`（`__NR_uname`）或 `MOV X8, #56; SVC #0`（`__NR_openat`），说明它已经绕开了用户态 `libc.so` Hook，这类通道必须下沉到 KPM、`seccomp` 或内核源码层处理。

---

## 4. ⚡ 我的理解轨迹 & 当初卡壳点（复习核心唤醒区）

- **最初状态**：听其他改机大佬提起过 KPM，暂不清楚它的具体定位、运行层级及与用户态 Hook / ROM 改动的区别。
- **当前状态**：`🌱 学习中`（已用 `uid == 10245` + `svc #0` 例子拆清 EL0 ShadowHook 与 EL1 KPM 的分工和风险边界）。

---

## 5. 🎯 复习盲测题（先想答案再展开）

<details>
<summary><strong>自测 1：</strong> 如果目标 App 绕过 `libc.so`，直接用汇编 `SVC #0` 发起 `__NR_uname` 查内核版本，ShadowHook 和 KPM 各自能不能拦住？</summary>

**解析**：ShadowHook 挂在用户态 `libc.so` 入口，`SVC #0` 直接切进内核态会绕过它；KPM 挂在内核函数（如 `__arm64_sys_newuname`）入口，所有进入内核的系统调用都逃不掉，能按 UID 精准改写返回。
</details>

<details>
<summary><strong>自测 2：</strong> 装了 KPM 之后，是不是就能彻底删掉 Hydra 里的 H4（改 `Build.*`）和 H7（改 `libAntiCheat.so` 内部 JSON）？</summary>

**解析**：不能。`Build.VERSION.SDK_INT` 已经缓存在 Java 静态内存里，读它不进内核；H7 `sub_1DE04` 是在目标 `.so` 内部纯内存拼 JSON，同样不触发系统调用。纯用户态逻辑仍需框架/用户态模块配合。
</details>
