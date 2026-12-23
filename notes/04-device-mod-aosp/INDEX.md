# 04 · 安卓改机与 AOSP 系统定制

涵盖五层设备指纹采集链与跨层一致性（Java API → Native libc → `svc` 直调 → 文件节点 → 硬件/TEE/协议栈）、AOSP 编译与启动链（`init`、`PropertyService`、`/dev/__properties__` 共享内存）、Framework 核心服务裁剪虚拟化、内核/GKI 节点接管与 SELinux 最小权限修补。交互专题页存放于 `./views/`。
