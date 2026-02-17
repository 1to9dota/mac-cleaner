"""
安全级别分析
负责对清理目标进行安全级别分类和统计
"""
from typing import List, Dict
from .models import CleanTarget, SafetyLevel, TargetType


# 安全规则配置
SAFETY_RULES = {
    SafetyLevel.SAFE: [
        TargetType.NODE_MODULES,
        TargetType.PYTHON_VENV,
        TargetType.PYTHON_CACHE,
        TargetType.PYENV_SITE_PACKAGES,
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


def analyze(targets: List[CleanTarget]) -> Dict[SafetyLevel, List[CleanTarget]]:
    """
    按安全级别分类清理目标

    Args:
        targets: 清理目标列表

    Returns:
        按安全级别分类的字典
    """
    result = {level: [] for level in SafetyLevel}

    for target in targets:
        result[target.safety].append(target)

    return result


def calculate_total_size(targets: List[CleanTarget]) -> int:
    """
    计算目标列表的总大小

    Args:
        targets: 清理目标列表

    Returns:
        总字节数
    """
    return sum(t.size for t in targets)


def get_summary(targets: List[CleanTarget]) -> Dict[str, any]:
    """
    生成清理目标汇总信息

    Args:
        targets: 清理目标列表

    Returns:
        汇总信息字典
    """
    classified = analyze(targets)

    return {
        "total_targets": len(targets),
        "total_size": calculate_total_size(targets),
        "safe_count": len(classified[SafetyLevel.SAFE]),
        "safe_size": calculate_total_size(classified[SafetyLevel.SAFE]),
        "cautious_count": len(classified[SafetyLevel.CAUTIOUS]),
        "cautious_size": calculate_total_size(classified[SafetyLevel.CAUTIOUS]),
        "dangerous_count": len(classified[SafetyLevel.DANGEROUS]),
        "dangerous_size": calculate_total_size(classified[SafetyLevel.DANGEROUS]),
    }
