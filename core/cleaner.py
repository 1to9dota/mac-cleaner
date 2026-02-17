"""
清理执行
负责执行删除操作，并返回清理结果
"""
import os
import shutil
from typing import List, Dict, Tuple, Callable, Optional
from .models import CleanTarget


def _validate_path(path: str) -> None:
    """
    验证路径安全性，不安全则抛出 ValueError

    安全规则：
    1. 路径不能包含 ..（防止路径穿越）
    2. 路径不能是软链接（先于 realpath 检查，确保错误信息精确）
    3. 路径必须在用户 home 目录之下

    Args:
        path: 要验证的路径

    Raises:
        ValueError: 路径不满足安全要求时
    """
    # 1. 拒绝包含 .. 的路径
    if ".." in path:
        raise ValueError(f"不安全路径（包含路径穿越 ..）：{path}")

    # 2. 拒绝软链接（在 realpath 之前检查，确保报错信息精确）
    #    若软链接指向 home 外，顺序颠倒时会报"超出目录范围"，不够准确
    if os.path.islink(path):
        raise ValueError(f"不安全路径（不允许删除软链接）：{path}")

    # 3. 路径必须在用户 home 目录下
    # 两边都用 realpath，确保 macOS /var → /private/var 等软链接被正确解析
    home = os.path.realpath(os.path.expanduser("~"))
    abs_path = os.path.realpath(path)
    if not abs_path.startswith(home + os.sep):
        raise ValueError(f"不安全路径（超出用户目录范围）：{path}")


def clean(
    targets: List[CleanTarget],
    on_progress: Optional[Callable[[int, int, CleanTarget], None]] = None
) -> Dict[str, any]:
    """
    清理指定的目标

    Args:
        targets: 要清理的目标列表
        on_progress: 进度回调，签名：(current, total, target) -> None
                     由调用方（CLI）负责显示进度条

    Returns:
        清理结果字典，包含：
        - success: 成功清理的目标列表
        - failed: 失败的目标及错误信息列表 [(CleanTarget, str)]
        - total_freed: 释放的总字节数
    """
    success = []
    failed = []
    total = len(targets)

    for i, target in enumerate(targets):
        # 安全验证（P0：删除前必须通过验证）
        try:
            _validate_path(target.path)
        except ValueError as e:
            failed.append((target, str(e)))
            if on_progress:
                on_progress(i + 1, total, target)
            continue

        # 执行删除
        try:
            shutil.rmtree(target.path)
            success.append(target)
        except Exception as e:
            failed.append((target, str(e)))

        if on_progress:
            on_progress(i + 1, total, target)

    return {
        "success": success,
        "failed": failed,
        "total_freed": sum(t.size for t in success)
    }


def dry_run(targets: List[CleanTarget]) -> Dict[str, any]:
    """
    模拟清理（不实际删除），用于预览

    Args:
        targets: 要清理的目标列表

    Returns:
        预览结果字典
    """
    return {
        "targets": targets,
        "total_size": sum(t.size for t in targets),
        "total_count": len(targets)
    }


def clean_single(target: CleanTarget) -> Tuple[bool, str]:
    """
    清理单个目标（带路径安全验证）

    Args:
        target: 要清理的目标

    Returns:
        (成功标志, 错误信息)
    """
    try:
        _validate_path(target.path)
        shutil.rmtree(target.path)
        return True, ""
    except Exception as e:
        return False, str(e)
