"""
扫描引擎
负责遍历热点目录，计算大小，返回清理目标列表
"""
import os
from typing import List, Callable, Optional
from .models import CleanTarget, TargetType, SafetyLevel


# 扫描规则配置
SCAN_PATTERNS = {
    # 开发依赖（从用户 home 目录出发，目录名匹配）
    "node_modules": "node_modules",
    "venv": ".venv",
    "pycache": "__pycache__",

    # 固定路径
    "pyenv_site_packages": "~/.pyenv/versions",  # 使用 os.walk 深度遍历
    "library_caches": "~/Library/Caches",
    "npm_cache": "~/.npm/_cacache",
    "pip_cache": "~/.cache/pip",
    "homebrew_cache": "~/Library/Caches/Homebrew",
}

# 最大遍历深度（防止扫描过深导致超时）
MAX_SCAN_DEPTH = 4


def calculate_size(path: str) -> int:
    """
    递归计算目录大小

    Args:
        path: 目录路径

    Returns:
        总字节数
    """
    total = 0
    try:
        for entry in os.scandir(path):
            try:
                if entry.is_file(follow_symlinks=False):
                    total += entry.stat().st_size
                elif entry.is_dir(follow_symlinks=False):
                    total += calculate_size(entry.path)
            except (PermissionError, OSError):
                # 跳过无权限或有问题的文件
                continue
    except (PermissionError, OSError):
        # 跳过无权限的目录
        pass

    return total


def _find_named_dirs(root: str, target_name: str, max_depth: int = MAX_SCAN_DEPTH) -> List[str]:
    """
    从 root 开始，用 os.walk 查找名为 target_name 的目录
    - 最多遍历 max_depth 层
    - 发现目标后不继续向下遍历（避免扫描 node_modules 内部的 node_modules）

    Args:
        root: 起始目录（绝对路径）
        target_name: 要查找的目录名
        max_depth: 最大遍历深度

    Returns:
        找到的目标路径列表
    """
    root = os.path.normpath(root)
    if not os.path.isdir(root):
        return []

    root_depth = root.count(os.sep)
    results = []

    try:
        for dirpath, dirs, _ in os.walk(root, topdown=True, followlinks=False):
            current_depth = dirpath.count(os.sep) - root_depth

            # 超过深度限制，不再深入
            if current_depth >= max_depth:
                dirs.clear()
                continue

            # 查找目标目录（就地修改 dirs 来控制遍历方向）
            found = [d for d in dirs if d == target_name]
            for d in found:
                full_path = os.path.join(dirpath, d)
                # 跳过软链接（如 Raycast extensions/node_modules → /Applications/...）
                if not os.path.islink(full_path):
                    results.append(full_path)
                dirs.remove(d)  # 无论是否软链接，都不再向下遍历

    except (PermissionError, OSError):
        pass

    return results


def scan(
    on_progress: Optional[Callable[[str], None]] = None
) -> List[CleanTarget]:
    """
    扫描所有可清理目标

    Args:
        on_progress: 进度回调，签名：(message: str) -> None
                     由调用方（CLI）负责显示进度

    Returns:
        清理目标列表
    """
    targets = []
    home = os.path.expanduser("~")

    def _notify(msg: str):
        """通知进度（如果有回调）"""
        if on_progress:
            on_progress(msg)

    # 扫描 node_modules
    _notify("扫描 node_modules...")
    for path in _find_named_dirs(home, "node_modules"):
        size = calculate_size(path)
        if size > 0:
            targets.append(CleanTarget(
                type=TargetType.NODE_MODULES,
                path=path,
                size=size,
                safety=SafetyLevel.SAFE
            ))

    # 扫描 Python 虚拟环境
    _notify("扫描 Python 虚拟环境...")
    for path in _find_named_dirs(home, ".venv"):
        size = calculate_size(path)
        if size > 0:
            targets.append(CleanTarget(
                type=TargetType.PYTHON_VENV,
                path=path,
                size=size,
                safety=SafetyLevel.SAFE
            ))

    # 扫描 Python 缓存
    _notify("扫描 Python 缓存...")
    for path in _find_named_dirs(home, "__pycache__"):
        size = calculate_size(path)
        if size > 0:
            targets.append(CleanTarget(
                type=TargetType.PYTHON_CACHE,
                path=path,
                size=size,
                safety=SafetyLevel.SAFE
            ))

    # 扫描 pyenv site-packages（谨慎级别：删了需要重新 pip install）
    _notify("扫描 pyenv site-packages...")
    pyenv_root = os.path.expanduser("~/.pyenv/versions")
    for path in _find_named_dirs(pyenv_root, "site-packages", max_depth=6):
        size = calculate_size(path)
        if size > 0:
            targets.append(CleanTarget(
                type=TargetType.PYENV_SITE_PACKAGES,
                path=path,
                size=size,
                safety=SafetyLevel.CAUTIOUS  # P0 修复：从 SAFE 改为 CAUTIOUS
            ))

    # 扫描 npm 缓存（固定路径，直接检查）
    _notify("扫描 npm 缓存...")
    npm_cache = os.path.expanduser(SCAN_PATTERNS["npm_cache"])
    if os.path.isdir(npm_cache) and not os.path.islink(npm_cache):
        size = calculate_size(npm_cache)
        if size > 0:
            targets.append(CleanTarget(
                type=TargetType.NPM_CACHE,
                path=npm_cache,
                size=size,
                safety=SafetyLevel.SAFE
            ))

    # 扫描 pip 缓存（固定路径，直接检查）
    _notify("扫描 pip 缓存...")
    pip_cache = os.path.expanduser(SCAN_PATTERNS["pip_cache"])
    if os.path.isdir(pip_cache) and not os.path.islink(pip_cache):
        size = calculate_size(pip_cache)
        if size > 0:
            targets.append(CleanTarget(
                type=TargetType.PIP_CACHE,
                path=pip_cache,
                size=size,
                safety=SafetyLevel.SAFE
            ))

    # 扫描 Homebrew 缓存（固定路径，直接检查）
    _notify("扫描 Homebrew 缓存...")
    brew_cache = os.path.expanduser(SCAN_PATTERNS["homebrew_cache"])
    if os.path.isdir(brew_cache) and not os.path.islink(brew_cache):
        size = calculate_size(brew_cache)
        if size > 0:
            targets.append(CleanTarget(
                type=TargetType.HOMEBREW_CACHE,
                path=brew_cache,
                size=size,
                safety=SafetyLevel.SAFE
            ))

    # 扫描系统缓存（谨慎级别，只扫描第一层）
    _notify("扫描系统缓存...")
    caches_root = os.path.expanduser(SCAN_PATTERNS["library_caches"])
    # 跳过 Homebrew（已单独处理）和重要系统缓存
    SKIP_CACHES = {'Homebrew', 'com.apple.', 'CloudKit', 'Safari'}
    if os.path.isdir(caches_root):
        try:
            for entry in os.scandir(caches_root):
                if not entry.is_dir(follow_symlinks=False):
                    continue
                # 跳过重要系统缓存
                if any(skip in entry.name for skip in SKIP_CACHES):
                    continue
                size = calculate_size(entry.path)
                if size > 0:
                    targets.append(CleanTarget(
                        type=TargetType.SYSTEM_CACHE,
                        path=entry.path,
                        size=size,
                        safety=SafetyLevel.CAUTIOUS
                    ))
        except (PermissionError, OSError):
            pass

    return targets
