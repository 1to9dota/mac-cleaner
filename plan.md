# Mac Space Cleaner - 设计文档

**创建时间：** 2026-02-17
**项目定位：** 救火型 Mac 空间清理工具（CLI）
**开发周期：** Day 1-2（MVP）+ Week 3-4（MCP 扩展）

---

## 1. 项目概述

### 1.1 痛点

- 💥 **磁盘使用率 97%**（165GB/228GB），只剩 6.8GB 可用空间
- 📦 开发依赖占用大量空间（node_modules、.venv、__pycache__）
- 🗑️ 系统缓存堆积（npm、pip、Homebrew、系统缓存 10GB+）
- ⏱️ 手动清理耗时且容易误删

### 1.2 解决方案

**Mac Space Cleaner** - AI 原生的空间清理助手

- **快速扫描**：5 分钟内扫描热点目录，覆盖 80% 可清理空间
- **智能分析**：安全级别标记（✅ 安全 / ⚠️ 谨慎 / 🚫 高风险）
- **交互确认**：分类展示 + 用户确认，避免误删
- **一键清理**：批量删除，立刻见效

### 1.3 MVP 范围

**Day 1-2 实现：**
- ✅ 扫描开发依赖（node_modules、.venv、__pycache__）
- ✅ 扫描系统缓存（npm、pip、Homebrew、~/Library/Caches）
- ✅ 安全级别分析
- ✅ Rich 表格展示
- ✅ 交互式清理

**后续迭代（Week 3-4）：**
- 🔮 MCP Server 集成（AI 辅助决策）
- 🔮 自定义扫描规则
- 🔮 自动监控（定时扫描 + 提醒）

### 1.4 商业化路径

- **Week 1-2**：开源 CLI（GitHub 引流）
- **Week 3-4**：包装成 MCP 插件（AI 原生增强）
- **商业模式**：开源基础版 + Pro 功能（自动监控、报告导出）

---

## 2. 架构设计

### 2.1 技术栈

- **语言**：Python 3.11+
- **CLI 框架**：Typer（现代化、易学）
- **输出美化**：Rich（表格、进度条、颜色）
- **配置管理**：YAML

### 2.2 文件结构

```
mac-cleaner/
├── core/                     # 核心逻辑（可复用）
│   ├── __init__.py
│   ├── models.py            # 数据模型
│   ├── scanner.py           # 扫描引擎
│   ├── analyzer.py          # 安全级别分析
│   └── cleaner.py           # 清理执行
├── cli/                     # CLI 层（薄壳）
│   ├── __init__.py
│   └── main.py              # Typer 命令入口
├── config/                  # 配置文件
│   └── rules.yaml           # 扫描规则（硬编码 → 配置化）
├── mcp/                     # MCP Server（Week 3-4）
│   └── server.py            # MCP 接口
├── tests/                   # 测试
│   └── test_core.py         # 核心模块测试
├── requirements.txt         # 依赖
├── README.md                # 使用文档
└── plan.md                  # 本文档
```

### 2.3 核心模块设计

#### `core/models.py` - 数据模型

```python
from enum import Enum
from dataclasses import dataclass

class SafetyLevel(Enum):
    """安全级别"""
    SAFE = "✅ 安全"
    CAUTIOUS = "⚠️  谨慎"
    DANGEROUS = "🚫 高风险"

class TargetType(Enum):
    """清理目标类型"""
    NODE_MODULES = "node_modules"
    PYTHON_VENV = ".venv"
    PYTHON_CACHE = "__pycache__"
    NPM_CACHE = "npm 缓存"
    PIP_CACHE = "pip 缓存"
    HOMEBREW_CACHE = "Homebrew 缓存"
    SYSTEM_CACHE = "系统缓存"

@dataclass
class CleanTarget:
    """清理目标"""
    type: TargetType          # 类型
    path: str                 # 完整路径
    size: int                 # 字节数
    safety: SafetyLevel       # 安全级别

    def size_human(self) -> str:
        """人类可读的大小"""
        for unit in ['B', 'KB', 'MB', 'GB']:
            if self.size < 1024:
                return f"{self.size:.1f}{unit}"
            self.size /= 1024
        return f"{self.size:.1f}TB"
```

#### `core/scanner.py` - 扫描引擎

**职责：**
- 遍历热点目录
- 计算大小（递归统计）
- 返回 `List[CleanTarget]`

**扫描规则（硬编码）：**
```python
SCAN_PATTERNS = {
    # 开发依赖
    "node_modules": "~/**/node_modules",
    "venv": "~/**/.venv",
    "pycache": "~/**/__pycache__",
    "pyenv_site_packages": "~/.pyenv/versions/**/lib/python*/site-packages",

    # 系统缓存
    "library_caches": "~/Library/Caches/*",
    "npm_cache": "~/.npm/_cacache",
    "pip_cache": "~/.cache/pip",
    "homebrew_cache": "~/Library/Caches/Homebrew",
}
```

**关键实现：**
```python
def scan() -> List[CleanTarget]:
    """扫描所有目标"""
    targets = []

    # 扫描 node_modules
    for path in find_dirs("~/**/node_modules"):
        size = calculate_size(path)
        targets.append(CleanTarget(
            type=TargetType.NODE_MODULES,
            path=path,
            size=size,
            safety=SafetyLevel.SAFE
        ))

    # ... 其他扫描逻辑

    return targets

def calculate_size(path: str) -> int:
    """递归计算目录大小"""
    total = 0
    for entry in os.scandir(path):
        if entry.is_file():
            total += entry.stat().st_size
        elif entry.is_dir():
            total += calculate_size(entry.path)
    return total
```

#### `core/analyzer.py` - 安全级别分析

**职责：**
- 根据规则判断安全级别
- 返回分类汇总

**安全规则（硬编码）：**
```python
SAFETY_RULES = {
    SafetyLevel.SAFE: [
        TargetType.NODE_MODULES,
        TargetType.PYTHON_VENV,
        TargetType.PYTHON_CACHE,
        TargetType.NPM_CACHE,
        TargetType.PIP_CACHE,
        TargetType.HOMEBREW_CACHE,
    ],
    SafetyLevel.CAUTIOUS: [
        TargetType.SYSTEM_CACHE,  # 可能影响性能
    ],
    SafetyLevel.DANGEROUS: [
        # 配置文件、Claude 相关等（默认不扫描）
    ],
}
```

**关键实现：**
```python
def analyze(targets: List[CleanTarget]) -> Dict[SafetyLevel, List[CleanTarget]]:
    """按安全级别分类"""
    result = {level: [] for level in SafetyLevel}

    for target in targets:
        result[target.safety].append(target)

    return result

def calculate_total_size(targets: List[CleanTarget]) -> int:
    """计算总大小"""
    return sum(t.size for t in targets)
```

#### `core/cleaner.py` - 清理执行

**职责：**
- 执行删除操作
- 返回清理结果

**关键实现：**
```python
import shutil
from rich.progress import Progress

def clean(targets: List[CleanTarget]) -> Dict[str, any]:
    """清理目标"""
    success = []
    failed = []

    with Progress() as progress:
        task = progress.add_task("[green]清理中...", total=len(targets))

        for target in targets:
            try:
                shutil.rmtree(target.path)
                success.append(target)
            except Exception as e:
                failed.append((target, str(e)))

            progress.update(task, advance=1)

    return {
        "success": success,
        "failed": failed,
        "total_freed": sum(t.size for t in success)
    }
```

#### `cli/main.py` - CLI 入口

**职责：**
- 提供命令行接口
- 调用 core 模块
- Rich 输出

**命令设计：**
```bash
mac-cleaner scan   # 扫描 + 展示
mac-cleaner clean  # 交互式清理
```

**关键实现：**
```python
import typer
from rich.console import Console
from rich.table import Table
from core import scanner, analyzer, cleaner

app = typer.Typer()
console = Console()

@app.command()
def scan():
    """扫描可清理项"""
    console.print("[bold blue]🔍 扫描中...[/bold blue]")

    # 扫描
    targets = scanner.scan()
    classified = analyzer.analyze(targets)

    # 展示表格
    table = Table(title="可清理项")
    table.add_column("类型", style="cyan")
    table.add_column("路径", style="magenta")
    table.add_column("大小", style="green")
    table.add_column("安全级别", style="yellow")

    for target in targets:
        table.add_row(
            target.type.value,
            target.path,
            target.size_human(),
            target.safety.value
        )

    console.print(table)

    # 汇总
    safe_size = analyzer.calculate_total_size(classified[SafetyLevel.SAFE])
    cautious_size = analyzer.calculate_total_size(classified[SafetyLevel.CAUTIOUS])

    console.print(f"\n📊 汇总：")
    console.print(f"  ✅ 安全项：{safe_size / 1024**3:.2f}GB")
    console.print(f"  ⚠️  谨慎项：{cautious_size / 1024**3:.2f}GB")

@app.command()
def clean():
    """交互式清理"""
    # 先扫描
    targets = scanner.scan()
    classified = analyzer.analyze(targets)

    # 确认安全项
    if classified[SafetyLevel.SAFE]:
        confirm = typer.confirm("清理所有安全项？")
        if confirm:
            result = cleaner.clean(classified[SafetyLevel.SAFE])
            console.print(f"✅ 已清理 {len(result['success'])} 项，释放 {result['total_freed'] / 1024**3:.2f}GB")

    # 确认谨慎项
    if classified[SafetyLevel.CAUTIOUS]:
        confirm = typer.confirm("清理谨慎项？（可能影响性能）")
        if confirm:
            result = cleaner.clean(classified[SafetyLevel.CAUTIOUS])
            console.print(f"✅ 已清理 {len(result['success'])} 项，释放 {result['total_freed'] / 1024**3:.2f}GB")

if __name__ == "__main__":
    app()
```

---

## 3. 实现步骤

### Day 1（核心模块）

**任务清单：**

1. **初始化项目** (30min)
   - [ ] 创建目录结构
   - [ ] `requirements.txt`：typer、rich
   - [ ] 初始化 git 仓库

2. **实现 `core/models.py`** (30min)
   - [ ] SafetyLevel 枚举
   - [ ] TargetType 枚举
   - [ ] CleanTarget dataclass
   - [ ] size_human() 方法

3. **实现 `core/scanner.py`** (2h)
   - [ ] SCAN_PATTERNS 配置
   - [ ] scan() 函数（遍历目录）
   - [ ] calculate_size() 函数（递归统计）
   - [ ] 测试：扫描 ~/test-project

4. **实现 `core/analyzer.py`** (1h)
   - [ ] SAFETY_RULES 配置
   - [ ] analyze() 函数（分类）
   - [ ] calculate_total_size() 函数

5. **实现 `core/cleaner.py`** (1h)
   - [ ] clean() 函数（删除）
   - [ ] 进度条集成（Rich Progress）
   - [ ] 错误处理

**Day 1 输出：**
- ✅ 核心模块完成
- ✅ 可以通过 Python 脚本调用测试

---

### Day 2（CLI + 测试 + 打包）

**任务清单：**

1. **实现 `cli/main.py`** (2h)
   - [ ] scan 命令（展示表格）
   - [ ] clean 命令（交互式清理）
   - [ ] Rich 表格美化

2. **测试验证** (1h)
   - [ ] 创建测试项目（node_modules、.venv）
   - [ ] 运行 `mac-cleaner scan`
   - [ ] 运行 `mac-cleaner clean`
   - [ ] 验证删除成功

3. **文档编写** (1h)
   - [ ] README.md（安装、使用、示例）
   - [ ] 添加使用截图

4. **打包发布** (30min)
   - [ ] 配置 `setup.py`（可执行命令）
   - [ ] 测试安装：`pip install -e .`
   - [ ] 测试命令：`mac-cleaner --help`

**Day 2 输出：**
- ✅ CLI 工具完成
- ✅ 可以直接运行 `mac-cleaner` 命令
- ✅ README 文档完善

---

## 4. 测试策略

### 4.1 单元测试

**`tests/test_core.py`**
```python
import pytest
from core.scanner import calculate_size
from core.analyzer import analyze
from core.models import SafetyLevel

def test_calculate_size():
    """测试大小计算"""
    # 创建测试目录
    # 验证大小计算正确

def test_analyze():
    """测试安全级别分类"""
    # 验证分类正确
```

### 4.2 集成测试

**手动测试流程：**
1. 创建测试项目：
   ```bash
   mkdir -p ~/test-clean/project1/node_modules
   mkdir -p ~/test-clean/project2/.venv
   # 创建一些文件
   ```

2. 运行扫描：
   ```bash
   mac-cleaner scan
   ```

3. 验证输出：
   - 表格显示正确
   - 大小计算准确
   - 安全级别标记正确

4. 运行清理：
   ```bash
   mac-cleaner clean
   ```

5. 验证结果：
   - 目录已删除
   - 磁盘空间释放

### 4.3 真实场景测试

**在实际项目中测试：**
```bash
cd /Users/zekunmac/_HUB_LOCAL/AgentRating
mac-cleaner scan  # 应该检测到 node_modules
```

---

## 5. 后续迭代

### Week 3-4：MCP Server 集成

**目标：**
- 在 Claude Code / Desktop 中使用
- AI 辅助决策（分析、建议）

**实现计划：**

1. **创建 `mcp/server.py`**
   ```python
   from mcp.server import MCPServer
   from core import scanner, analyzer, cleaner

   server = MCPServer("mac-cleaner")

   @server.tool()
   def scan_space():
       """扫描可清理空间"""
       targets = scanner.scan()
       classified = analyzer.analyze(targets)
       return classified

   @server.tool()
   def clean_space(targets: List[str]):
       """清理指定项"""
       result = cleaner.clean(targets)
       return result
   ```

2. **配置 MCP**
   ```json
   {
     "mcpServers": {
       "mac-cleaner": {
         "command": "python",
         "args": ["/path/to/mac-cleaner/mcp/server.py"]
       }
     }
   }
   ```

3. **使用场景**
   ```
   User: "帮我清理一下磁盘空间"
   Claude: [调用 scan_space()] "发现 3.5GB 可清理空间：
           - node_modules (2GB)
           - npm 缓存 (1GB)
           - pip 缓存 (500MB)
           建议清理 node_modules 和缓存。是否执行？"
   User: "清理"
   Claude: [调用 clean_space()] "已清理 3.5GB 空间"
   ```

---

## 6. 关键决策记录

### 6.1 为什么选择 Python？

- ✅ 用户熟悉（已有多个 Python 项目）
- ✅ 跨平台（Mac/Linux/Windows）
- ✅ 丰富的库（Typer、Rich）
- ✅ 易于集成 MCP

### 6.2 为什么选择 Typer + Rich？

- ✅ Typer：现代化 CLI 框架，比 argparse 简洁
- ✅ Rich：专业的终端输出，表格、进度条、颜色
- ✅ 轻量级：只依赖 2 个库

### 6.3 为什么核心逻辑独立？

- ✅ 可复用：CLI / MCP / Web 都能调用
- ✅ 易测试：核心逻辑不依赖 CLI
- ✅ 易扩展：加 MCP 不用重写核心代码

### 6.4 为什么硬编码规则（MVP）？

- ✅ 快速实现：2 天上线
- ✅ 满足当前需求：开发者场景固定
- ✅ 后续可配置化：YAML 配置文件

---

## 7. 依赖清单

**`requirements.txt`**
```
typer>=0.9.0
rich>=13.0.0
```

**安装：**
```bash
pip install -r requirements.txt
```

---

## 8. 使用示例

### 安装
```bash
cd /Users/zekunmac/_HUB_LOCAL/mac-cleaner
pip install -e .
```

### 扫描
```bash
mac-cleaner scan
```

**输出：**
```
🔍 扫描中...

┏━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━┳━━━━━━━━━━┓
┃ 类型         ┃ 路径                             ┃ 大小   ┃ 安全级别 ┃
┡━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━╇━━━━━━━━━━┩
│ node_modules │ ~/AgentRating/node_modules       │ 500MB  │ ✅ 安全   │
│ node_modules │ ~/AI-TradeGotchi/web/node_modules│ 800MB  │ ✅ 安全   │
│ npm缓存      │ ~/.npm/_cacache                  │ 2GB    │ ✅ 安全   │
│ 系统缓存     │ ~/Library/Caches/Safari          │ 1GB    │ ⚠️  谨慎  │
└──────────────┴──────────────────────────────────┴────────┴──────────┘

📊 汇总：
  ✅ 安全项：3.3GB
  ⚠️  谨慎项：1.0GB
```

### 清理
```bash
mac-cleaner clean
```

**交互：**
```
清理所有安全项？[y/n]: y
✅ 已清理 3 项，释放 3.30GB

清理谨慎项？（可能影响性能）[y/n]: n
跳过谨慎项
```

---

## 9. 风险与缓解

| 风险 | 影响 | 缓解措施 |
|------|------|----------|
| 误删重要文件 | 高 | 安全级别分类 + 交互确认 |
| 扫描时间过长 | 中 | 只扫热点目录，控制在 5 分钟内 |
| 删除失败（权限问题） | 中 | 错误处理 + 失败列表展示 |
| 计算大小耗时 | 低 | 异步扫描 + 进度条（V2） |

---

## 10. 成功标准

**MVP 完成标准：**
- ✅ 5 分钟内完成扫描
- ✅ 准确识别 node_modules、.venv、缓存
- ✅ Rich 表格展示清晰
- ✅ 交互式清理流程顺畅
- ✅ 实际清理 3GB+ 空间

**商业化标准（Week 3-4）：**
- ✅ MCP Server 可在 Claude Code 中调用
- ✅ AI 能给出清理建议
- ✅ GitHub 开源，README 完善
- ✅ 有 10+ 个 star

---

## 附录：参考资料

- [Typer 文档](https://typer.tiangolo.com/)
- [Rich 文档](https://rich.readthedocs.io/)
- [MCP Server 开发指南](https://modelcontextprotocol.io/)
