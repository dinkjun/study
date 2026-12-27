# 04 · 安卓改机与 AOSP 系统定制

涵盖五层设备指纹采集链与跨层一致性（Java API → Native libc → `svc` 直调 → 文件节点 → 硬件/TEE/协议栈）、AOSP 编译与启动链（`init`、`PropertyService`、`/dev/__properties__` 共享内存）、Framework 核心服务裁剪虚拟化、内核/GKI 节点接管与 SELinux 最小权限修补。交互专题页存放于 `./views/`。

## 已归档知识卡片

- [Android 核心系统路径（`/dev/__properties__`、`/proc/self/*`）、属性前缀与 C 字符串 `\0`](./android-key-paths-and-properties.md) — `🌱 学习中`（2026-12-27）
- [Bionic 属性 32 位 `serial` 序列锁与原子内存序（`RELAXED` vs `RELEASE`）](./bionic-prop-serial-seqlock-and-atomics.md) — `🌱 学习中`（2026-12-27）
- [KPM（KernelPatch Module）内核态动态改机插件原理与边界](./kpm-kernelpatch-module.md) — `🌱 学习中`（2026-12-28）
- [Android 五层同源设备画像与原生下沉架构总图](./five-layer-device-profile-architecture.md)（配 [交互透视板](./views/five-layer-architecture-board.html)）— `🌱 学习中`（2026-12-28）
