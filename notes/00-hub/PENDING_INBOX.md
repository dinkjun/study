# 待攻克问题暂存箱（PENDING_INBOX）

> **使用约定**：
> 1. 平时在干活排障模式中撞见值得深挖的底层机制，只需随口说一句**“先把这个点记进待学清单”**，即静默追加到下方列表，绝不打断当前工作流。
> 2. 学习模式中途若临时有急事，说一句**“先挂起”**，当前未结案的追问现场与卡壳点也会暂存于此，下次空闲时说**“看看待学清单”**或**“继续上次挂起的问题”**即可无缝接回。

## 📌 挂起中 / 待深挖清单

- [ ] **[04-device-mod-aosp / 02-cpp-native-linux]** `elf_loader_hydra_v1.c` 中 `resetprop_patch_property`（`L446–L465`）后半段：为什么检查 `HYDRA_PROP_LONG_FLAG (1U << 16)`、`mprotect_range` 4KB/16KB 页边界位运算掩码 `~(page - 1)`，以及 `prop_info.serial` 为什么要 `+2` 并把 `len << 24` 拼进高 8 位？（来源：`hydra-elf-loader` 行内批注断点 `L445`）
- [ ] **[02-cpp-native-linux]** `parse_config_file`（`L319–L332`）中的二级指针 `prop_entry_t **prev = &g_prop_table;` 无特判原地删除单向链表节点的内存指针对齐推演。
