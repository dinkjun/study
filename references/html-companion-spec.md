# 双层无源码 HTML 伴读页生成硬规范

本规范约束 `re-mod-study` 生成的所有 `.html` 伴读视图，确保在 Antigravity 交付件面板与外部浏览器（跨设备从 `dinkjun/study` 仓库直接双击打开）两端均 100% 稳定渲染、零行号漂移、零无意义滚动。

---

## 1. 双层分工原则

1. **第一层：项目总控 `DFS 逐函数全行精注伴读器`**（模板：`../templates/dfs-callstack-template.html`）
   - **何时生成**：用户开始阅读一份核心源码文件或新项目模块时生成一张总控页，后续推进同一文件时持续增量更新该页。
   - **严格「一函数一栈帧」**：严禁把 `A() -> B() -> C()` 多个上下级函数捏合进同一个节点！调用树中每个函数独立占一个栈帧，严格按入口函数从第 1 行向下的 **深度优先（DFS）压栈/弹栈顺序** 编排。
   - **中栏「单函数 0 省略全行精注 + 底部深挖」双区结构**：
     - 不放整份千行源码左栏，但**当前选中的单个函数必须从头 `{` 到尾 `}` 逐行完整连续展示，绝不跳行摘句**（避免上下文断片）；
     - 采用 VS Code Dark+ 语法配色，每一行代码右侧紧跟 `// 白话精注`，严格遵循用户的 **5 条个人注释基因**：
       1. **零跳步全覆盖**：连判空返回（`if (!p) return -1;`）、关闭句柄、记账自增（`count++`）也逐行点明作用；
       2. **宏与编译期常量当场展开真值**：绝不只写“设为默认值”，必须当场写出该宏对应的真实数值/路径/权限含义（如 `SPOOF_SDK_INT` 注明展开为 `35 / Android 15`，`PROP_VALUE_MAX` 注明 `92 字节 = 91 字符 + '\0'`，`0755` 注明具体读写执行权限）；
       3. **陌生库函数与标志位当场拆参**：遇到 `calloc`、`strtol`、`strtok_r`、`O_CLOEXEC`、JNI 函数等，直接在行尾点明全称、每个参数含义与成功/失败返回值；
       4. **指针与内存修改讲清物理动作**：如头尾指针怎么移动、在哪一格原地写入 `'\0'` 把字符串劈成两半；
       5. **复杂语句上方垫 1~2 行预告注释**：遇到结构体强转、JNI 方法签名 `(参数)返回值`、位掩码对齐等绕弯处，先在该行正上方垫 1~2 行 `//` 把前置规则摆清楚。
     - 调用子函数的代码行末尾直接内嵌 `[⏬ 钻进 子函数名 (L行号)]` 按钮；代码块下方紧接 **「单行注释写不下的背后门道（为什么这么写 & 写反/漏写会踩什么坑）」** 问答卡。
   - **何时自动内嵌「分帧可控动态内存沙盘」（五类主动触发信号，无需等用户提醒）**：
     1. **多指针换手与动态数据结构**：单/双链表头插尾插、二级指针 `**prev` 原地删节点、哈希桶链、树/环形队列，或初学者易混淆「`struct` 0 字节图纸 vs `calloc/malloc` 独立堆实例 vs 栈上临时指针变量」处；
     2. **跨函数「先建表、后消费」远距离接力**：上游循环建好内存结构（如 `load_defaults` + `prop_table_add`），下游隔数百行再通过 `for (e = head; e; e = e->next)` 遍历或查表（如 `resetprop_patch_all`、`prop_table_lookup`）——**必须把同一个多幕沙盘同时挂载到上游建表帧与下游消费帧**（通过 `node.animId` 共享，按当前帧智能默认打开对应幕），让用户读到下游随时就地重放建表全过程；
     3. **原地缓冲区劈分与游标移动**：`trim`、`next_line`、`strtok_r` 原地写 `'\0'` 截断，或三段式新堆块 `memcpy` 偏移拼接；
     4. **位域掩码、共享内存布局与无锁状态机**：页对齐位掩码 `~(page - 1)`、柔性数组 `char name[0]`、32 位 `serial` 奇偶序列锁读写交替；
     5. **逆向与 Hook 间接跳转链**：Inline Hook 指令覆盖与 Trampoline 原函数回跳、ELF GOT/PLT 重定位、C++ `vptr -> vtable` 虚表分发、JNI `JNIEnv` 函数表寻址。
   - **动态沙盘四条硬标准（`ANIM_MODULES` 插槽规范）**：
     - **「左演示动图 + 右操控与联动代码」一屏双栏同看（严禁上下长篇堆叠！）**：必须使用 `md:grid-cols-12` 左右并排布局——**左侧 7 列放动态内存画布**（顶部并排「全局静态区 + 函数栈帧区」，中部「自动折行无横向截断的堆内存链条区」，底部紧贴「本拍物理动作解说 + `for` 拍点灯」），**右侧 5 列放操控台与合并式紧凑联动代码窗**（多段短关联函数合并进同一代码框避免上下双框占高），确保一屏之内**无需滚动滚轮即可左手看动图变化、右手点下一拍并看高亮代码行**；
     - **单步可逆 + 行号 1:1 联动**：严禁做成一闪而过无法暂停的纯播放动画；必须提供 `⏮` / `◀ 上一拍 (,)` / `▶ 慢放` / `下一拍 (.) ▶` 与拍点直跳圆点，且每一拍同步高亮右侧联动代码窗与下方主代码窗中正在执行的那一行；
     - **三大物理内存区同屏拆解**：显式拆开 **「🏛️ 全局静态/只读区」**、**「⚡ 当前函数调用栈区（直观呈现函数 `return` 时临时指针销毁消失）」** 与 **「🏗️ 堆内存/共享内存区（带门牌号地址与显式指向箭头的实体储物柜）」**；
     - **必含反例/覆写对照幕 + 可收可放零遮挡**：对顺序敏感的核心指针操作专门配备 3~4 拍错误写反反例幕；展开沙盘时自动隐藏顶部冗余简介卡以省出首屏高度，支持快捷键 `M` 一键收放动图切回全行精注阅读。

2. **第二层：单点深潜 `三列一屏平铺专题透视板`**（模板：`../templates/topic-board-template.html`）
   - **何时生成**：针对单个硬核知识点（如内存结构体与柔性数组、位掩码与无锁序列锁、二级指针链表删除、ELF GOT/PLT 动态重定位、跨层指纹拦截矩阵），当文字解释超过一屏或需要交互沙盘推演时生成。
   - **版式**：无源码栏，顶部横向步骤胶囊（支持键盘 `←` `→` 切步），下方 `4 : 4 : 4` 三列一屏横向平铺（左列：设计动机与流向 + VS Code 路标；中列：1~2 行题眼表达式拆解；右列：交互推演器或空间结构对比图）。

---

## 2. VS Code 跨平台 / WSL / 跨电脑双源跳转协议规范

### 2.1 精确 URI 构造规则
- **Windows 本地盘符路径**（如 `E:\proj\main.c`）：
  `vscode://file/E:/proj/main.c:<line>:1`
- **WSL 原生 UNC 挂载路径**（如 `\\wsl.localhost\Ubuntu-20.04\home\user\a.c`，用户使用 Windows VS Code 直接打开 WSL 目录时的主流模式）：
  **必须保留 `file` 后的双斜杠 `//`** 以触发 VS Code 内部 `URI.file(e.fsPath)` 的 UNC 主机名提取，直接复用已打开窗口并精准跳行：
  `vscode://file//wsl.localhost/Ubuntu-20.04/home/user/a.c:<line>:1`
- **VS Code Remote-WSL 扩展模式**（仅当确认用户安装了 `ms-vscode-remote.remote-wsl` 并以远程窗口打开时作为可选切换）：
  `vscode://vscode-remote/wsl+Ubuntu-20.04/home/user/a.c:<line>:1`

### 2.2 跨电脑双跳转源（原工程 ⇄ Study 仓库快照）
每个归档进仓库的 HTML 顶栏均配置 `PATH_PROFILES` 切换按钮：
1. **`primary`（主力机原工程路径）**：指向用户当前学习的真实工程路径（如 WSL UNC 路径）；
2. **`snapshot`（Study 仓库备份路径）**：指向 `~/.gemini/config/skills/re-mod-study/projects/<project-slug>/snapshots/<filename>`（Windows 路径 `vscode://file/C:/Users/<user>/.gemini/config/skills/re-mod-study/projects/...` 并支持在网页顶栏一键自定义本地仓库根路径前缀，确保换到任何一台没装原工程的电脑上点行号都能自动用 VS Code 打开备份源码并跳到对应行！）。

---

## 3. 三条工程铁律（生成后必跑 `scripts/anchor_verify.py`）

1. **零肉眼数行号**：
   - 严禁模型凭记忆或无行号文本块心算行号！
   - 写 HTML 前必须运行：
     `python scripts/anchor_verify.py dump-lines <源码路径> --start 1 --end 300` 或 `locate <源码路径> "<代码片段>"` 获取物理行号；
   - 写完 HTML 后必须运行：
     `python scripts/anchor_verify.py check <html路径> --source <源码路径>`
     脚本会自动校验所有 `{ line: N, code: '...' }` 与源码第 `N` 行前缀 100% 吻合；若用户在 VS Code 中新增了多行注释导致行号整体下移，可运行 `python scripts/anchor_verify.py reanchor <html路径> --source <源码路径>` 自动按原句重算刷新全页行号！
2. **沙箱 `iframe` 防白屏铁律**：
   - 仅加载唯一允许的样式脚本：`<script src="https://www.gstatic.com/antigravity/web/dev/tailwindcss.min.js"></script>`，严禁引用任何其他外部 CDN；
   - **严禁裸调 `localStorage` / `sessionStorage` / `indexedDB` / `document.cookie`**（沙箱 `iframe` 无 `allow-same-origin`，读取属性即抛 `SecurityError` 中断渲染），一律走 `try/catch` 内存回退封装；
   - **严禁调用 `element.scrollIntoView()`**（会穿透滚动外层视口导致画面乱跳），统一使用容器局部 `getBoundingClientRect()` 差值配合 `container.scrollTo()`，且滚动容器底部预留 `pb-24` / `pb-28` 避开 Antigravity 底部居中的悬浮提问框。
3. **双端自适应主题变量**：
   - 统一使用语义化 CSS 变量（`bg-[var(--background)]`、`bg-[var(--card)]`、`text-[var(--foreground)]`、`text-[var(--muted-foreground)]`、`border-[var(--border)]`、`text-[var(--primary)]`），**严禁在 `<style>` 的 `:root` 中硬编码声明颜色覆盖宿主变量**；
   - 仅通过 `<head>` 内联 JS 检测 `getComputedStyle(document.documentElement).getPropertyValue('--background').trim()` 为空时（即脱离 Antigravity 在外部浏览器独立打开归档文件时）动态注入护眼深色兜底变量。
