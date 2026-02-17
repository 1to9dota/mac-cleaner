# Mac Space Cleaner

> 5 分钟扫出 20GB 可清理空间的 Mac 磁盘清理工具
>
> *A fast Mac disk cleaner that finds 20GB+ of junk in 5 minutes.*

---

## 功能特性 Features

- **快速扫描**：深度限制 + `os.walk` 优化，5 分钟内完成扫描
- **覆盖全面**：node_modules、.venv、__pycache__、npm/pip/Homebrew 缓存、系统缓存
- **三级安全**：每项标注安全级别，避免误删

  | 级别 | 含义 | 示例 |
  |------|------|------|
  | ✅ 安全 | 可放心删除，随时可重装 | node_modules、pip 缓存 |
  | ⚠️ 谨慎 | 删除后影响性能（需重建缓存） | pyenv site-packages、系统缓存 |
  | 🚫 高风险 | 不建议清理 | 配置文件等 |

- **交互确认**：分类展示，逐级确认，不误删
- **安全防护**：路径穿越检查、软链接拒绝、home 目录边界校验

---

## 安装 Installation

```bash
git clone https://github.com/your-username/mac-cleaner.git
cd mac-cleaner
pip install -e .
```

安装完成后 `mac-cleaner` 命令即可全局使用。

---

## 使用方法 Usage

### 扫描磁盘空间

```bash
mac-cleaner scan
```

扫描全部可清理项，输出 Rich 表格 + 汇总，**不删除任何文件**。

### 预览清理内容（推荐先跑）

```bash
mac-cleaner clean --dry-run
```

展示将要清理的内容，**不实际删除**，确认无误后再执行清理。

### 交互式清理

```bash
mac-cleaner clean
```

分安全级别逐步确认，按 `y/n` 决定是否清理每一类。

---

## 示例输出 Demo

```
🔍 开始扫描...

          ✅ 安全项（可放心清理）
┏━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━┳━━━━━━━━━━━━━━┓
┃ 类型               ┃ 路径                               ┃       大小 ┃   安全级别   ┃
┡━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━╇━━━━━━━━━━━━━━┩
│ node_modules       │ ~/AgentRating/node_modules         │    823.4MB │    ✅ 安全   │
│ node_modules       │ ~/AI-TradeGotchi/web/node_modules  │    512.1MB │    ✅ 安全   │
│ npm 缓存           │ ~/.npm/_cacache                    │      2.1GB │    ✅ 安全   │
│ pip 缓存           │ ~/.cache/pip                       │    341.2MB │    ✅ 安全   │
│ Homebrew 缓存      │ ~/Library/Caches/Homebrew          │    198.7MB │    ✅ 安全   │
└────────────────────┴───────────────────────────────────┴────────────┴──────────────┘

          ⚠️  谨慎项（清理后可能影响性能）
┏━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━┳━━━━━━━━━━━━━━┓
┃ 类型               ┃ 路径                               ┃       大小 ┃   安全级别   ┃
┡━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━╇━━━━━━━━━━━━━━┩
│ 系统缓存           │ ~/Library/Caches/Firefox           │      1.2GB │   ⚠️  谨慎   │
│ 系统缓存           │ ~/Library/Caches/JetBrains         │    876.3MB │   ⚠️  谨慎   │
└────────────────────┴───────────────────────────────────┴────────────┴──────────────┘

╭──────────────────────────────────────────────────────────────╮
│ 📊 扫描汇总                                                  │
│                                                              │
│   总计：123 项，20.28GB                                      │
│                                                              │
│   ✅ 安全项：118 项，18.05GB                                 │
│   ⚠️  谨慎项：5 项，2.23GB                                   │
│   🚫 高风险项：0 项，0.00GB                                  │
│                                                              │
│ 💡 运行 mac-cleaner clean 开始交互式清理                     │
╰──────────────────────────────────────────────────────────────╯
```

---

## 扫描范围 What Gets Scanned

| 类型 | 路径 | 安全级别 |
|------|------|----------|
| node_modules | `~/**/node_modules`（深度 ≤4 层） | ✅ 安全 |
| Python 虚拟环境 | `~/**/.venv`（深度 ≤4 层） | ✅ 安全 |
| Python 缓存 | `~/**/__pycache__`（深度 ≤4 层） | ✅ 安全 |
| npm 缓存 | `~/.npm/_cacache` | ✅ 安全 |
| pip 缓存 | `~/.cache/pip` | ✅ 安全 |
| Homebrew 缓存 | `~/Library/Caches/Homebrew` | ✅ 安全 |
| pyenv site-packages | `~/.pyenv/versions/**/site-packages` | ⚠️ 谨慎 |
| 系统缓存 | `~/Library/Caches/*`（排除系统关键项） | ⚠️ 谨慎 |

---

## 安全机制 Safety

删除前强制通过三重路径验证：

1. **拒绝路径穿越**：包含 `..` 的路径直接拒绝
2. **拒绝软链接**：`islink()` 检查，防止误删链接目标
3. **Home 边界校验**：`realpath` 解析后必须在 `~/` 内（兼容 macOS `/private/var` 等软链接）

---

## 后续计划 Roadmap

- [ ] **MCP Server 版本**：接入 Claude Code / Claude Desktop，AI 辅助决策
  ```
  User: "帮我清理一下磁盘"
  Claude: [调用 scan_space()] 发现 20GB 可清理空间，建议清理 node_modules 和缓存...
  ```
- [ ] 自定义扫描规则（YAML 配置）
- [ ] 定时扫描 + 提醒
- [ ] 清理报告导出

---

## 技术栈 Tech Stack

- **Python 3.11+**
- **Typer** — 命令行框架
- **Rich** — 终端美化（表格、进度条、颜色）

---

## License

MIT
