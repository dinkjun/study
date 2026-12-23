# 双层无源码 HTML 伴读页生成硬规范

本规范约束 `re-mod-study` 生成的所有 `.html` 伴读视图，确保在 Antigravity 交付件面板与外部浏览器（跨设备从 `dinkjun/study` 仓库直接双击打开）两端均 100% 稳定渲染、零行号漂移、零无意义滚动。

---

## 1. 双层分工原则

1. **第一层：项目总控 `DFS 调用栈伴读器`**（模板：`../templates/dfs-callstack-template.html`）
   - **何时生成**：用户开始阅读一份核心源码文件或新项目模块时生成一张总控页，后续推进同一文件时持续增量更新该页。
   - **组织顺序**：严格按照入口函数从第 1 行有效语句向下的 **深度优先（DFS）调用树顺序** 编排节点（父函数某行调了子函数 → 压栈钻进子函数 → 直至 `🍃` 叶子函数 → 弹栈返回父函数紧邻的下一行）。
   - **严禁内嵌完整源码列**：用户在 VS Code 中看完整源码；中栏仅按函数内顺序列出关键语句的 **1 行原句锚点 + 白话拆解 + 子函数钻取按钮**。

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
