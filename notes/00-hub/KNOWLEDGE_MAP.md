# 全局知识地图（KNOWLEDGE_MAP）

> **使用约定**：每次进入学习模式或反向抽查前，先快速读取本表掌握基线——已标 `🔨 已吃透` 的概念直接作为已知跳板类比，不再重复铺垫基础；每次用户明确表示“懂了 / 明白了”结案归档时，同步更新本表对应条目与最后更新时间。

## 状态图例
- `🌱 学习中`：已建立初步认知或正在结合项目推进
- `🔨 已吃透`：已通过大白话复述或核心难点辨析确认掌握
- `🔄 待复习`：抽查时发现遗忘或存在边界模糊，需二次巩固

---

## 01 · Java & ART 应用层基石 (`notes/01-java-art/`)

| 知识点 | 状态 | 实战关联（逆向 / 改机） | 笔记与伴读视图 | 更新日期 |
| :--- | :---: | :--- | :--- | :---: |
| *(待沉淀)* | - | ClassLoader / 反射代理 / ART / Binder Java | - | - |

---

## 02 · C/C++、编译链接与 Linux/ARM 底层 (`notes/02-cpp-native-linux/`)

| 知识点 | 状态 | 实战关联（逆向 / 改机） | 笔记与伴读视图 | 更新日期 |
| :--- | :---: | :--- | :--- | :---: |
| 单向链表头插法、`calloc` 清零、`xstrdup` 堆副本与 `for` 游标遍历 | `🌱 学习中` | Hydra Loader 运行时属性表 `g_prop_table` 建表、后写覆盖与 `resetprop_patch_all` 遍历 | [singly-linked-list-head-insert-and-traversal.md](../02-cpp-native-linux/singly-linked-list-head-insert-and-traversal.md) · 四幕沙盘 | 2026-12-27 |
| 不透明句柄（Opaque Pointer）强转、偏移验真与零长数组 `char name[0]` | `🌱 学习中` | Hydra Layer 0 `resetprop_patch_property` L449–L450（`prop_info` 布局卡尺与偏移校验） | [opaque-pointer-and-zero-length-array.md](../02-cpp-native-linux/opaque-pointer-and-zero-length-array.md) | 2026-12-27 |
| JNI `JNIEnv` 获取、线程附加与反射改写 Java 静态字段 | `🌱 学习中` | Hydra H4/H8 覆写 Zygote 预缓存 `Build.*` 与 `http.agent` | 关联项目：`projects/hydra-elf-loader/` | 2026-12-24 |
| Linux 直接系统调用 `syscall(__NR_*)` 绕过 libc | `🌱 学习中` | Loader 安全区 `raw_open/read/newfstatat` 防踩自身 Hook | 关联项目：`projects/hydra-elf-loader/` | 2026-12-24 |

---

## 03 · 安卓逆向工程 (`notes/03-android-reverse/`)

| 知识点 | 状态 | 实战关联（逆向 / 改机） | 笔记与伴读视图 | 更新日期 |
| :--- | :---: | :--- | :--- | :---: |
| `/proc/self/maps` 基址轮询与无符号 SO 偏移 Inline Hook | `🌱 学习中` | Hydra H7 异步定位并挂钩 `libAntiCheat.so` 私有函数 | 关联项目：`projects/hydra-elf-loader/` | 2026-12-24 |
| `memfd_create` + `android_dlopen_ext` 内存无盘加载 SO | `🌱 学习中` | Frida Gadget `stealth=1` 匿名文件加载防路径扫描 | 关联项目：`projects/hydra-elf-loader/` | 2026-12-24 |
| ShadowHook Native Inline Hook 原理、跳板与 `SHARED` 共享模式 | `🌱 学习中` | Hydra Loader `install_spoof_hooks` (`L1112`) 挂钩 H1–H7 | [shadowhook-inline-hook-basics.md](../03-android-reverse/shadowhook-inline-hook-basics.md) | 2026-12-28 |

---

## 04 · 安卓改机与 AOSP 系统定制 (`notes/04-device-mod-aosp/`)

| 知识点 | 状态 | 实战关联（逆向 / 改机） | 笔记与伴读视图 | 更新日期 |
| :--- | :---: | :--- | :--- | :---: |
| Bionic `/dev/__properties__` 内存布局与 `serial` 序列锁 | `🌱 学习中` | Hydra Layer 0 `resetprop_patch_property`（当前读至 L452） | [bionic-prop-serial-seqlock-and-atomics.md](../04-device-mod-aosp/bionic-prop-serial-seqlock-and-atomics.md) · 第 5 步沙盘 | 2026-12-27 |
| 系统属性双通道拦截（`__system_property_get` + `read_callback`） | `🌱 学习中` | Hydra H1 + H1b 封堵 Android 8+ 新版属性读取穿透 | 关联项目：`projects/hydra-elf-loader/` | 2026-12-24 |
| Android 核心系统路径（`/dev/__properties__`、`/proc/self/*`）、属性前缀与 C 字符串 `\0` | `🌱 学习中` | Hydra Loader 全局路径依赖与 `ro.`/`persist.` 属性读写规则 | [android-key-paths-and-properties.md](../04-device-mod-aosp/android-key-paths-and-properties.md) | 2026-12-27 |
| KPM（KernelPatch Module）内核态动态挂钩与用户态 Hook 边界 | `🌱 学习中` | APatch/KernelPatch `.kpm` 拦截 `svc #0` 直调，与 ShadowHook/AOSP 互补 | [kpm-kernelpatch-module.md](../04-device-mod-aosp/kpm-kernelpatch-module.md) | 2026-12-28 |
| Android 五层同源设备画像与原生下沉架构总图 | `🌱 学习中` | L1–L5 全局蓝图、单一真值源、`Hydra v1 ➔ LineageOS 23.2` 下沉路线与 L5 红线 | [five-layer-device-profile-architecture.md](../04-device-mod-aosp/five-layer-device-profile-architecture.md) · [交互透视板](../04-device-mod-aosp/views/five-layer-architecture-board.html) | 2026-12-28 |

---

## 05 · 在研项目伴学进度 (`projects/`)

| 项目代号 | 原工程路径 | 当前 DFS 栈位置 | 状态 | 最近同步 |
| :--- | :--- | :--- | :---: | :---: |
| `hydra-elf-loader` | `\\wsl.localhost\Ubuntu-20.04\home\djcccccc\android\lineage-23.2\system\agentos\loader\elf_loader_hydra_v1.c` | `JNI_OnLoad` → `install_spoof_hooks` (`L1112 shadowhook_init`) | 进行中 | 2026-12-28 |
