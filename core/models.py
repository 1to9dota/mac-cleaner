"""
数据模型定义
包含清理目标类型、安全级别和清理目标数据类
"""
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
    PYENV_SITE_PACKAGES = "pyenv site-packages"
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
        size = self.size
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size < 1024:
                return f"{size:.1f}{unit}"
            size /= 1024
        return f"{size:.1f}TB"
