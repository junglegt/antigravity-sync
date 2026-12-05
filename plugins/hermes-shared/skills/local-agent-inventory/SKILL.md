---
name: local-agent-inventory
description: "Use when 盘点本机 agent 或安排多 agent 分工（routing）."
version: 1.1.0
author: Hermes Agent
license: MIT
platforms: [macos, linux, windows]
metadata:
  hermes:
    tags: [agents, inventory, macos, organization, symlink, claude-code, codex, deepseek]
    related_skills: [hermes-agent, claude-code, codex]
---

# 本机智能体盘点与统一整理

回答「本机装了哪些智能体 / 它们装在哪 / 帮我整理到一起」这类问题。产物是一个总目录 + 一份索引 + 一个统一启动命令，而不是一篇说明文。

## When to Use / 何时用

- 「梳理本机安装的智能体」「这台电脑上有哪些 AI agent」
- 「把 agent 的程序文件整理到一起，一目了然」
- 新装或卸载某个 agent 之后，刷新清单与索引
- 用户抱怨「不知道东西都装哪了」「几个 agent 的会话找不到」

## 铁律（违反即破坏用户环境）

1. **只做符号链接，绝不移动程序本体。** `.app` 移动会断掉 LaunchServices 注册和 Electron 的 `app-update.yml` 自动更新；npm 全局包和 git 安装目录（如 `~/.hermes/hermes-agent`，`--version` 会校验路径）移动后直接跑不起来。整理 = 在原位建链接 + 写索引，不是搬家。用户说「整理到一起」时，按这条解释给他听。
2. **「命令找不到」不等于「没装」。** GUI-only 的 agent 没有命令行（DeepSeek Harness 只有 `/Applications` 里的桌面端），必须扫 `/Applications` 和 `~/Applications`。反向也要防：`command -v` 会命中 shell 内建/别名（`continue` 是 zsh 关键字），别把它写进清单。
3. **每条结论都要有实测输出。** 版本号、路径、占用、会话数一律来自命令结果；不确定是什么的 `.app` 读 `Contents/Info.plist`（`CFBundleIdentifier` / `CFBundleShortVersionString`）或查官网，不要凭包名猜定位。
4. **改配置先备份，密钥只动权限不动内容。** `cp config.yaml config.yaml.bak-<reason>-$(date +%Y%m%d%H%M%S)`；发现明文 token 的配置文件，`chmod 600` 并在回复里点出来，绝不改写、不回显密钥值。
5. **回复形状：中文、结论先行、表格化。** 先一句总数/结论，再分「已安装 / 未安装 / 提醒」三块；每个 agent 给版本、形态、入口、模型接入、数据目录。

## 步骤

### 1. 实测盘点

跑 `scripts/inventory-probe.sh`（只读探针，先快速模式；需要占用或会话数再加 `--size` / `--sessions`）。要覆盖四类位置：

- PATH 里的命令：`command -v hermes claude codex opencode gemini aider goose qwen amp crush cursor-agent`
- 包管理器：`npm ls -g --depth=0`、`brew list --formula`
- `~/.<name>` 配置目录：`~/.claude`、`~/.codex`、`~/.gemini`、`~/.dsh`、`~/.openclaw`、`~/.aider*`
- 应用目录：`ls /Applications | grep -iE 'cursor|windsurf|claude|chatgpt|copilot|zed|trae|kimi|hermes|ollama'`

另记：`ollama`/`lmstudio`（本地模型服务）、`docker ps`（容器化 agent）——没有就明确写「未安装」。

### 2. 建统一目录（默认 `~/AI-Agents`）

```
~/AI-Agents/
├── README.md            总索引：agent 一览 + 物理位置清单 + 目录结构 + 用法 + 注意
├── agent                统一命令（list / status / open / edit + 各 agent 启动）
├── 01-Hermes/           <App>.app → /Applications/...、数据与配置 → ~/.hermes、说明.md
├── 02-<next>/           ...
└── 会话归档/
    ├── 索引.md          三家会话的时间/条数/首句/大小对照表
    └── <agent>/         指向原始会话文件的链接
```

链接用 `ln -sfn <绝对路径> <链接名>`；数据目录也建链接（`数据与配置 → ~/.claude`），用户点一下就进配置。两侧编号前缀（`01-`）保证 Finder 顺序稳定。

### 3. 写索引 README

三张表缺一不可：① 一览（名称/版本/形态/怎么启动/模型接入）；② 物理位置清单（程序本体、命令入口、配置、凭据、会话、技能插件、工作区、占用，按 agent 分列）；③ 目录结构说明。最后固定加「三条注意」：别移动 `.app`、改位置前先想清楚、多 agent 是否共用同一 provider（单点风险）。

### 4. 统一命令 `agent`

bash 脚本，子命令：无参=`list`、`status`、`open`、`edit`、`path`、每个 agent 一个启动项（`open -a` 或 `exec <cmd> "$@"`）。取版本：`hermes --version | head -1 | awk '{print $3}'`（**已含 `v` 前缀，别再拼一个**）、`claude --version | awk '{print $1}'`、macOS 应用 `PlistBuddy -c 'Print :CFBundleShortVersionString'`。`status` 里的占用用 6 小时缓存（`du -sh` 遍历 7G 级目录要 8–20 秒），进程用 `pgrep -f "<App>.app/Contents/MacOS"`。

加入 PATH 要幂等：`grep -q "AI-Agents" ~/.zshrc || ...`，先 `cp ~/.zshrc ~/.zshrc.bak-<reason>-<ts>`，追加一行 `case ":$PATH:" in *":$HOME/AI-Agents:"*) ;; *) export PATH="$HOME/AI-Agents:$PATH" ;; esac`，并在回复里告诉用户「删掉这一行即撤销」。

### 5. 会话档案（跨 agent 不互通，这点必须先说清）

| agent | 会话存放 | 可读性 |
|---|---|---|
| Hermes | `~/.hermes/state.db` 的 `sessions` 表（`id/title/message_count/model/started_at`）+ `messages` 表；`sessions/` 目录里只有 request dump | 用 sqlite3 或桌面端 |
| Claude Code | `~/.claude/projects/<把工作目录 / 换成 ->/<uuid>.jsonl`，逐行 JSON，`type=="user"` 的第一条是首句 | 纯文本可直读 |
| DeepSeek Harness | `~/.dsh/sessions/<编码工作区>/session-<uuid>/session.v4.jsonl.zstd` | **zstd 压缩**，无 zstd 命令/库时读不了，只能在应用内看 |

`hermes import-agent <agent>` **只搬配置，不搬会话**：指令文件（`CLAUDE.md`/`AGENTS.md`）、命令权限 allowlist/denylist、MCP 配置、skills 目录；`~/.claude` 里没有这些时 dry-run 会显示全部 skipped 且没有任何文件被改。所以要「导入某家的历史」时，如实说明做不到，改做归档索引（链接 + 时间/条数/首句表），并保留原文不动。

### 6. 收尾验证（全过才回话）

- `find ~/AI-Agents -type l ! -exec test -e {} \; -print` 无输出 = 无断链
- 每个 agent 亲测一次：`<cmd> --version`、GUI 的看 `pgrep`
- Hermes：`hermes config check`、`hermes doctor`、`hermes plugins list`
- 新 shell 里 `zsh -ic 'command -v agent && agent list'`
- 回复里列出「验证证据」，并逐条说明改动过的东西怎么撤销（备份文件路径）

## 分工与协作（用户说「每个 agent 做擅长的事」时）

先纠正预期：**三家的会话库互不相通，不能靠「导入历史」实现协作**，协作只发生在命令行转调这一层。按能力分派（给判断依据，不给品牌偏好）：

| 任务类型 | 派给谁 | 依据 |
|---|---|---|
| 跨应用长链条（查资料 → 改文件 → 出文档 → 定时跑），需要记忆与历史 | Hermes | 唯一带技能库、长期记忆、cron、子智能体、桌面操控 |
| 单个代码目录内连续改动、跑测试、git | Claude Code | CLI 原生面向仓库；可被 `claude -p` 一次性外派 |
| 办公成品（docx/xlsx/pptx）边做边看、定制界面/插件 | DeepSeek Harness | 桌面端有成品预览与插件创造模式；装了 CLI 后 `dsh headless "任务"` 也能一次性外派 |
| 同一材料交叉核对 | 两家各做一遍再比对 | 同源模型下分歧点≈需要人工判断处，别当错误 |

外派用法（实测可用，约 3–4 秒返回）：

```bash
claude -p "把 analyze.py 里的空值过滤改成 dropna 并跑一次测试"
```

- Claude Code 不认识第三方模型名（如 `deepseek-v4-flash`）时会打 `unrecognized_model` 警告并按 1M 上下文估算，**无害**，别当故障去修。
- **只有 GUI 的 agent 才无法程序化外派**。判断依据是 `command -v <cli>` 现测，不要沿用上一轮结论（本机 DeepSeek Harness 就从「无 CLI」变成「有 CLI」）。装了官方 CLI（`npm i -g @deepseek-ai/dsh`）后，`dsh headless "任务描述"` 就是外派入口。
- 外派前把输入说全（文件路径、目标、验收标准），对方看不到主对话上下文。
- **不要把「当前装了哪几个 agent」硬编码进脚本或技能正文**，清单会变；用探针脚本现测，路由表只写能力类别。

### DeepSeek Harness CLI（dsh）速查

```bash
npm i -g @deepseek-ai/dsh        # 主包 tarball 只 25K，但带 200 个依赖、约 841M
dsh --version                    # 本机 0.2.2-rc.1（桌面 app 是 0.2.1-rc.4，两者独立升级）
dsh web --no-open                # 本地 Web UI，默认 127.0.0.1:3080
dsh headless "任务描述"           # 跑一个任务、打印结果即退，适合外派
dsh tui                          # 终端界面
dsh plugin --profile web <pnpm…> # 插件管理；dsh --profile web --dump-config 看装配树
```

- 启动日志会给带一次性 token 的 URL（`http://127.0.0.1:3080/?token=...`）；**不带 token 直接访问返回 401**，不是服务没起来。
- 与桌面版共用 `~/.dsh`（凭据、会话目录），所以 web UI 里直接能看到 DeepSeek-V4.1-Flash / V4-Pro，无需重新登录。实测启动到可访问约 10–45 秒。
- engines 要求 Node ≥ 24.9.0；本机 Node 26.13.1 满足。

## 新增 / 卸载 agent 后的增量维护

1. 跑探针 `scripts/inventory-probe.sh --size --sessions`，对照上次清单找差异。
2. 新增：建 `NN-<名字>/`（`说明.md` + `.app`/命令链接 + `数据与配置` 链接）→ 补 README 的一览表、物理位置表、路由表 → `agent` 脚本加启动项与 `routes` 子命令条目 → 会话记录补进 `会话归档/索引.md`。
3. 卸载：确认用户真要删后，只删 `~/AI-Agents` 里的链接与 README/脚本条目，不碰程序本体；顺手清 `.cache` 里该 agent 的大小缓存。
4. 编号变动后同步脚本里写死的路径；能用 `$BASE/*/` 通配的就别写死序号。
5. 每轮维护后照旧跑完「收尾验证」六项。

## 陷阱

- **`npm i -g` 大依赖包会撞 420s 工具超时**：`@deepseek-ai/dsh` 有 200 个依赖（841M），本机装到 link 阶段被打断——包目录已完整、但 `/usr/local/bin/dsh` 没建。补法：`ln -sfn ../lib/node_modules/@deepseek-ai/dsh/lib/bin.js /usr/local/bin/dsh`（先 `head -1 lib/bin.js` 确认有 shebang），再用 `dsh --version` 验证；完整性看 `node_modules` 是否有 200 个子目录。
- **npx 缓存会白占一份全量依赖**：`~/.npm/_npx/<hash>` 可达数全 GB，全局安装后可直接删（`rm -rf ~/.npm/_npx/*`），npx 会自行重建。
- **不要用 `patch`/`write_file` 改 `~/.hermes/config.yaml`** —— Hermes 会直接拒绝（`Refusing to write to Hermes config file`）。一律走 `hermes config set KEY VALUE`，列表/映射值传 JSON：`hermes config set fallback_providers '[{"provider":"deepseek","model":"deepseek-v4-pro"}]'`。
- **`hermes fallback add` 是纯交互 picker，没有参数**，工具调用驱动不了；配置故障切换用上面的 `config set`，再 `hermes fallback list` 验证，并且先 `hermes auth list` 确认第二个凭证真能用（标 `auth failed (401)` 的 provider 当 fallback 等于没配）。
- **`du -sh` 会把 `status` 拖到 20 秒**（`~/.hermes` 常 7G+）。给大小结果加时间戳缓存，或把占用拆成单独子命令。
- **符号链接指向符号链接是安全的**：`/usr/local/bin/claude` 本身是指向 npm 包的链，再链一次仍可执行。不要为了「纯净」去改 npm 的安装位置。
- **`.asar`/Electron 应用没有版本文件**：版本只能从 `Info.plist` 的 `CFBundleShortVersionString` 读，别去翻 `app.asar`。
- **别替用户判断「哪个 agent 更好用」**：清单要给事实（版本、后端、会话量、占用），推荐只在他问时给，并标明依据。

## 支持文件

- `scripts/inventory-probe.sh` —— 只读盘点探针（入口/版本/数据目录/占用/会话数/运行状态），下次盘点直接跑，不要手打一串 `command -v`。
