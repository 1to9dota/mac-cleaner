"""
Mac Space Cleaner - 核心模块
提供扫描、分析、清理功能
"""
from .models import SafetyLevel, TargetType, CleanTarget
from .scanner import scan, calculate_size
from .analyzer import analyze, calculate_total_size, get_summary
from .cleaner import clean, dry_run, clean_single

__all__ = [
    # 模型
    'SafetyLevel',
    'TargetType',
    'CleanTarget',

    # 扫描
    'scan',
    'calculate_size',

    # 分析
    'analyze',
    'calculate_total_size',
    'get_summary',

    # 清理
    'clean',
    'dry_run',
    'clean_single',
]
