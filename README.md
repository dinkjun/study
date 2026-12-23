# re-mod-study · 安卓逆向与系统改机伴学知识库

面向 **Java/ART、C/C++ 与 Linux 底层、Android 逆向工程、Android 改机与 AOSP 系统定制** 的费曼式死磕学习教练 Skill 与跨设备同步知识库。

## 快速在新电脑部署

将本仓库直接克隆至 Antigravity 全局 Skills 目录即可一键启用（Skill 本体、历史通用笔记、项目走读进度、源码快照与交互伴读 HTML 全部随库就位）：

```powershell
git clone https://github.com/dinkjun/study.git "$HOME\.gemini\config\skills\re-mod-study"
```

> **安全提示**：`projects/` 目录下会归档在研项目的核心源码快照，请确保 GitHub 仓库 `dinkjun/study` 保持 **Private（私有）** 状态。内置同步脚本 `scripts/sync_study.ps1` 带有隐私门禁：检测到远程仓库为 Public 时会自动通过 `.git/info/exclude` 暂缓推送 `projects/` 目录，切换为 Private 后下次同步自动放行入库。

## 目录结构

```text
re-mod-study/
├── SKILL.md                        # 学习教练主规则（三档触发、防假懂闭环、双层 HTML 与归档契约）
├── references/
│   ├── html-companion-spec.md      # 双层 HTML 伴读页（DFS 调用栈总控 + 三列专题透视板）生成规范
│   └── note-card-template.md       # 增量知识卡片标准结构（强制实战映射 + 卡壳轨迹记录）
├── templates/
│   ├── dfs-callstack-template.html # 第一层：项目初读 DFS 调用栈入栈/出栈总控页样板
│   └── topic-board-template.html   # 第二层：单点硬骨头三列一屏平铺透视板样板
├── scripts/
│   ├── anchor_verify.py            # 源码原句行号零误差定位/重校准 + 沙箱防白屏静态与运行时自检
│   └── sync_study.ps1              # 多端防冲突自动同步脚本（pull --rebase + 隐私门禁 + 自动提交推送）
├── notes/
│   ├── 00-hub/
│   │   ├── KNOWLEDGE_MAP.md        # 全局知识地图与掌握状态基线（每次开讲前先读，防重复车轱辘话）
│   │   └── PENDING_INBOX.md        # 干活中途顺手暂存的待攻克问题箱
│   ├── 01-java-art/                # Java 核心机制、字节码、ClassLoader、反射代理、ART 与 Binder Java 层
│   ├── 02-cpp-native-linux/        # 指针与内存布局、vtable、JNI、ELF/Linker、ARM64 汇编与 Linux syscall
│   ├── 03-android-reverse/         # Smali/JADX、IDA/SO 还原与去混淆、Hook 体系、抓包脱壳与反检测绕过
│   └── 04-device-mod-aosp/         # 五层指纹一致性、init/PropertyService、Framework 裁剪、内核与 SELinux
└── projects/                       # 跨会话 / 跨无源码电脑项目伴学舱
    └── <project-slug>/
        ├── PROJECT_PROGRESS.md     # 项目架构地图、DFS 当前栈位置、已吃透/待跟读分支存档
        ├── snapshots/              # 核心源码文本快照（含 VS Code 行内批注备份）
        └── views/                  # 永久保留的项目总控 HTML 与派生专题 HTML
```
