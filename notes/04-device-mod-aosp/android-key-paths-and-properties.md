---
title: Android 核心系统路径（/dev/__properties__、/proc/self/*）、属性前缀与 C 字符串 \0
category: 04-device-mod-aosp
status: 🌱 学习中
companion_html: null
related_projects:
  - ../../projects/hydra-elf-loader/PROJECT_PROGRESS.md
updated: 2026-12-27
---

# Android 核心系统路径、属性前缀与 C 字符串 `\0`

> **一句话本质**：Android 的系统属性按前缀区分「只读 / 持久化 / 运行时状态」，底层靠 `/dev/__properties__` 共享内存实现免 IPC 极速读取；`/proc/self/*` 是 Linux 内核按进程实时拼出的内存视图；而 C 字符串末尾的 `\0`（`0x00`）则是告诉 `strcmp`/`strlen` 到哪停下的刹车牌。

---

## 1. Android 属性命名规范与 `\0` 终止符

以 `"ro.product.model\0"` 为例：

| 组成部分 | 含义与生命周期 | 常见例子 |
| :--- | :--- | :--- |
| **`ro.`**（Read-Only） | 开机早期写入后正常流程**只读不改**，多用于标识硬件/固件身份 | `ro.product.model`（手机机型）、`ro.build.version.sdk`（SDK 版本）、`ro.debuggable` |
| **`persist.`** | **持久化落盘**（存放在 `/data/property/`），手机重启后依然保留 | `persist.frida.enabled`（总开关）、`persist.frida.target`（目标包名单） |
| **`sys.` / `ctl.`** | 运行时动态状态（重启清零）或向 `init` 发启停系统服务的控制指令 | `sys.boot_completed`（开机完成标志）、`ctl.start` / `ctl.stop` |
| **`\0`（`0x00`）** | C 语言字符串**空字符结束标记**；C 字符串不自带长度字段，`strlen`/`strcmp` 顺着字节往后扫，撞见 `0x00` 立刻刹停 | `"abc"` 在内存占 4 字节：`0x61 0x62 0x63 0x00`（呼应 `xstrdup` 中的 `malloc(len + 1)`） |

> 💡 平时在 `getprop` 输出或 Java `String` 里看不到末尾的 `\0`；一旦钻进 C 内存和共享内存布局，每条字符串尾巴都必须补上这个看不见的 `0x00` 刹车字节，否则读取函数会一路冲过界把后面的垃圾内存也当成名字。

---

## 2. 安卓逆向与改机高频核心路径速查表

| 路径 | 物理本质 | 谁在写 / 谁在读 | 逆向 & 改机实战定位 |
| :--- | :--- | :--- | :--- |
| **`/dev/__properties__`** | Android **系统属性共享内存区**（`tmpfs` 映射文件集合） | `init` 进程开机加载并持有写权；普通 App 只读 `mmap` 映射进自身地址空间，查属性直接读内存免 Binder/Socket IPC | Layer 0 `resetprop_patch_property` 直改目标（普通 App 默认只读且受 SELinux 约束，改不动时退回 H1/H1b API 兜底） |
| **`/proc/self/cmdline`** | Linux 内核实时生成的**虚拟文件**（不占磁盘） | 内核维护；`self` 自动指向当前调用进程自己 | 读取当前进程名（应用包名或 `包名:子进程`），如 `read_process_name()` |
| **`/proc/self/maps`** | 当前进程的**虚拟内存映射地图**（每行记录起止地址、权限 `rwxp` 与对应 `.so` 路径） | 内核维护 | 既是 H7 寻址 `libAntiCheat.so` 基址的雷达，也是反检测扫 Frida/异常注入路径的重灾区 |
| **`/proc/self/fd/`** | 当前进程所有**已打开文件描述符句柄**目录 | 内核维护 | 排查隐藏文件、检测未关闭的调试句柄（所以 `load_memfd` 映射完立刻 `raw_close(mfd)`） |
| **`/system/build.prop`**（及 `/vendor/build.prop`） | 磁盘上的**出厂静态属性文本文件** | 构建 ROM 时写入，正常只读 | H5 `stat`（防比对文件大小）与 H6 `fopen`（重定向到干净副本）重点拦截对象 |
| **`/data/local/tmp/`** | **调试与临时中转目录**（shell/adb 可读写） | 开发者/脚本常放配置文件、干净输出文本与调试工具 | Hydra 的 `CONFIG_DIR` 与 `CLEAN_DIR`（普通非特权 App 跨权限访问可能失败，故冷启动走纯内存 `load_defaults`） |

---

## 3. 🔗 逆向 & 改机实战锚点

- **在逆向分析（IDA / Frida）里怎么看**：看到 Native 代码直接打开 `/proc/self/maps` 或 `/proc/self/fd`，基本可以判断它在做动态库基址查找或环境完整性自检；看到 `open("/dev/__properties__/...")` 或 `syscall(__NR_openat, ...)`，说明采集器正在尝试绕过上层 Hook 直探底层属性。
- **在系统改机 / AOSP 定制里怎么避坑**：改属性值时务必保持跨层一致——**共享内存（`/dev/__properties__`）+ API（H1/H1b）+ 命令（H2 `getprop`）+ 磁盘原件（H5/H6 `build.prop`）+ Java 缓存（H4 `Build.*`）**必须同源对齐，单改一层反而会被上下游交叉对账抓出破绽。

---

## 4. ⚡ 我的理解轨迹 & 当初卡壳点（复习核心唤醒区）

- **最初卡壳点**：第一次接触 Android 系统底层路径（如 `/dev/__properties__`）与 `"ro.product.model\0"` 写法，只模糊知道是要改的安卓属性，不了解路径对应的真实机制、前缀含义与 `\0` 终止符。
- **当前状态**：`🌱 学习中`（刚完成首轮速通拆解，下次遇到 `/proc/self/maps` 与 `build.prop` 拦截分支时再结合代码复习升阶为 `🔨 已吃透`）。

---

## 5. 🎯 复习盲测题（先想答案再展开）

<details>
<summary><strong>自测 1：</strong> 同样是读取设备信息，`/proc/self/maps` 和 `/system/build.prop` 在物理存储上有何根本区别？</summary>

**解析**：`/system/build.prop` 是真实躺在磁盘系统分区里的静态文本文件；`/proc/self/maps` 是 Linux 内核根据当前进程内存页表实时拼出来的虚拟视图，磁盘上占 0 字节。
</details>

<details>
<summary><strong>自测 2：</strong> 同样是系统属性，`ro.product.model` 和 `persist.frida.enabled` 各自的读写与重启留存规则是什么？</summary>

**解析**：`ro.`（Read-Only）开机写入后正常只读，用来标识硬件/系统静态身份；`persist.` 会落盘保存在 `/data/property/`，设备重启后值依然保留，适合存配置开关。
</details>
