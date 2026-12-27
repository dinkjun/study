---
title: C 单向链表头插法、calloc 独立堆节点与 for (e = head; e; e = e->next) 遍历
category: 02-cpp-native-linux
status: 🌱 学习中
companion_html: ../../projects/hydra-elf-loader/views/hydra_dfs_callstack.html
related_projects:
  - ../../projects/hydra-elf-loader/PROJECT_PROGRESS.md
updated: 2026-12-27
---

# C 单向链表头插法、`calloc` 独立堆节点与 `for` 游标遍历

> **一句话本质**：`typedef struct` 只是占 0 字节的图纸；每次 `calloc` 都在堆区新造一间带独立门牌号的储物柜；头插法通过「先让新柜 `e->next` 拉住旧车头，再把全局便签 `g_prop_table` 改指新柜」两拍完成 O(1) 插队与后写覆盖；下游 `for (e = g_prop_table; e; e = e->next)` 用栈上临时游标 `e` 顺着 `next` 箭头逐节跳到 `NULL` 刹停，全程不动全局表头。
>
> 🎬 **交互四幕动态内存沙盘**：在项目伴读页 [hydra_dfs_callstack.html](../../projects/hydra-elf-loader/views/hydra_dfs_callstack.html) 的 `load_defaults` / `prop_table_add` / `resetprop_patch_all` / `prop_table_lookup` 栈帧顶部随时可分拍慢放。

---

## 1. 三大物理内存分区与关键代码

```c
// 静态全局区（进程活着一直存在）
static prop_entry_t *g_prop_table = NULL; // 唯一车头便签（8B 指针）
static int g_prop_count = 0;              // 节点总数记账器

// 头插建节点（L240–L249）
prop_entry_t *e = calloc(1, sizeof(prop_entry_t)); // 堆区新造独立 24B 储物柜并清零
if (!e) return;
e->key   = xstrdup(key);   // 堆区独立拷贝字符串（malloc(len + 1) 防 Off-by-One）
e->value = xstrdup(value);
e->next  = g_prop_table;   // ★ 换手第 1 拍：新柜先伸手拉住旧车头！
g_prop_table = e;          // ★ 换手第 2 拍：全局车头便签改写为新柜地址！
g_prop_count++;

// 下游顺藤摸瓜遍历（L471 resetprop_patch_all / L252 prop_table_lookup）
for (prop_entry_t *e = g_prop_table; e; e = e->next) {
    ...
}
```

1. **为什么多次写 `e->key` 绝不会覆盖前面存的数据**：`e` 是函数栈帧上的临时指针变量，每次调用 `prop_table_add()` 时 `calloc` 都会在堆区分配一间全新门牌号（`0x1000`、`0x2000`、`0x3000`）的储物柜；函数 `return` 时栈变量 `e` 销毁，但堆里的储物柜全部保留并由 `g_prop_table` 一路串着。
2. **为什么 L246 与 L247 两行顺序绝对不能写反**：若先执行 `g_prop_table = e;`，旧表头地址当场丢失（整条老链表内存泄漏）；紧接着 `e->next = g_prop_table;` 变成 `e->next = e`（自己指向自己形成自环），后续任意 `for` 遍历都会无限原地打转卡死进程。
3. **头插法天然实现后写覆盖**：越晚插进来的节点排在最前面车头；查表函数 `prop_table_lookup` 从车头往后扫，第一时间撞上同名新值直接 `return`，后面的同名旧值自动被遮蔽。
4. **`for (prop_entry_t *e = g_prop_table; e; e = e->next)` 四拍心跳**：
   - `① 初次赋初值`：在栈上建临时游标 `e = g_prop_table`（全局 `g_prop_table` 纹丝不动，所以遍历完后还能被 H1 反复查表）；
   - `② 判空条件`：`e != NULL` 为真进循环体，读到车尾当初填下的 `NULL` 时为假精准刹停；
   - `③ 步进跳格`：`e = e->next` 先从当前柜子的 `+16` 格读出下一节门牌号，再覆盖写进栈游标 `e`。

---

## 2. 🔗 逆向 & 改机实战锚点

- **在逆向分析（IDA / SO 还原）里长什么样**：
  - 64 位去符号 SO 里，单链表遍历常反编译成 `for (i = qword_xxx; i; i = *(QWORD *)(i + 16))`（看到循环步进是取自身偏移 `+0x10` 赋给自己，立刻秒认出这是 `e = e->next` 链表遍历！）。
  - 看到 `strlen(s)` 后配 `malloc(len + 1)` + `memcpy` + `buf[len] = 0`，即为手写安全版 `strdup`；若漏掉 `+ 1` 就是经典的堆单字节溢出（Off-by-One）漏洞点。
- **在系统改机 / AOSP 定制里怎么落地与避坑**：
  - Loader 冷启动时间窗口极其紧张（Android 15 秒启动超时），`load_defaults()` 纯内存头插建 83 项属性链耗时 `<1ms`，配合头插覆盖机制可随时热叠加 `overrides` 规则而无需每次遍历去重。

---

## 3. ⚡ 我的理解轨迹 & 当初卡壳点（复习核心唤醒区）

- **最初卡壳点 1**：没系统学过 C 结构体和指针，疑惑 `typedef struct prop_entry` 与 `e->key` 每次赋值为什么不会把上一次的属性冲掉。
- **最初卡壳点 2**：看到 `g_prop_table = e;` 直接覆写全局变量时担心把旧数据盖没了；且往前读到 `resetprop_patch_all()` 的 `for (e = g_prop_table; e; e = e->next)` 时，和几百行前的 `prop_table_add()` 断了联系。
- **想通的关键点**：用「0 字节图纸 + 堆区独立门牌储物柜（`0x1000 / 0x2000 / 0x3000`）+ 全局车头便签 `g_prop_table` + 栈上临时游标 `e`」配合四幕左图右码动态沙盘一拍拍看清：新柜先伸手拉旧头，便签再挪到新柜，下游 `for` 只是拿栈游标顺着 `next` 一格格跳到 `NULL`。

---

## 4. 🎯 复习盲测题（先想答案再展开）

<details>
<summary><strong>自测 1：</strong> 在 `resetprop_patch_all()` 跑完 `for (prop_entry_t *e = g_prop_table; e; e = e->next)` 后，为什么后面的 H1 钩子调 `prop_table_lookup()` 依然能从头遍历整张表？</summary>

**解析**：循环里移动的是栈上临时游标 `e`（最后变成 `NULL` 并随函数返回销毁），全局变量 `g_prop_table` 全程纹丝不动依然指向最新车头节点。
</details>

<details>
<summary><strong>自测 2：</strong> 如果把 `prop_table_add` 里的 `e->next = g_prop_table;` 和 `g_prop_table = e;` 两行写反，会出现哪两个严重后果？</summary>

**解析**：① 原有整条旧链表的唯一入口地址被覆盖丢失，造成内存泄漏；② 新节点的 `next` 指向了自己（`e->next = e` 自环），后续任意 `for` 遍历都会无限死循环卡死主线程。
</details>
