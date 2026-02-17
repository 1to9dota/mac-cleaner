"""
核心模块单元测试
测试 scanner、analyzer、cleaner 的核心功能
"""
import os
import pytest
from pathlib import Path
from core import (
    SafetyLevel, TargetType, CleanTarget,
    calculate_size, analyze, calculate_total_size,
    get_summary, dry_run, clean_single
)


# 测试数据路径
TEST_DATA_DIR = Path(__file__).parent.parent / "test_data"


class TestScanner:
    """测试扫描模块"""

    def test_calculate_size_empty_dir(self):
        """测试空目录大小计算"""
        empty_dir = TEST_DATA_DIR / "empty"
        empty_dir.mkdir(exist_ok=True)

        size = calculate_size(str(empty_dir))
        assert size == 0

    def test_calculate_size_with_files(self):
        """测试包含文件的目录大小计算"""
        # project1/node_modules 有一个 index.js 文件
        node_modules = TEST_DATA_DIR / "project1" / "node_modules"
        size = calculate_size(str(node_modules))

        assert size > 0, "node_modules 应该有内容"
        print(f"✅ node_modules 大小: {size} 字节")

    def test_calculate_size_nested(self):
        """测试嵌套目录大小计算"""
        project1 = TEST_DATA_DIR / "project1"
        size = calculate_size(str(project1))

        assert size > 0, "project1 应该有内容"
        print(f"✅ project1 总大小: {size} 字节")


class TestAnalyzer:
    """测试分析模块"""

    def test_analyze_classification(self):
        """测试安全级别分类"""
        targets = [
            CleanTarget(
                type=TargetType.NODE_MODULES,
                path="/test/node_modules",
                size=1000000,
                safety=SafetyLevel.SAFE
            ),
            CleanTarget(
                type=TargetType.PYTHON_VENV,
                path="/test/.venv",
                size=2000000,
                safety=SafetyLevel.SAFE
            ),
            CleanTarget(
                type=TargetType.SYSTEM_CACHE,
                path="/test/cache",
                size=500000,
                safety=SafetyLevel.CAUTIOUS
            ),
        ]

        result = analyze(targets)

        assert len(result[SafetyLevel.SAFE]) == 2
        assert len(result[SafetyLevel.CAUTIOUS]) == 1
        assert len(result[SafetyLevel.DANGEROUS]) == 0
        print("✅ 安全级别分类正确")

    def test_calculate_total_size(self):
        """测试总大小计算"""
        targets = [
            CleanTarget(
                type=TargetType.NODE_MODULES,
                path="/test/node_modules",
                size=1000000,
                safety=SafetyLevel.SAFE
            ),
            CleanTarget(
                type=TargetType.PYTHON_VENV,
                path="/test/.venv",
                size=2000000,
                safety=SafetyLevel.SAFE
            ),
        ]

        total = calculate_total_size(targets)
        assert total == 3000000
        print(f"✅ 总大小计算正确: {total} 字节")

    def test_get_summary(self):
        """测试汇总信息生成"""
        targets = [
            CleanTarget(
                type=TargetType.NODE_MODULES,
                path="/test/node_modules",
                size=1000000,
                safety=SafetyLevel.SAFE
            ),
            CleanTarget(
                type=TargetType.SYSTEM_CACHE,
                path="/test/cache",
                size=500000,
                safety=SafetyLevel.CAUTIOUS
            ),
        ]

        summary = get_summary(targets)

        assert summary["total_targets"] == 2
        assert summary["total_size"] == 1500000
        assert summary["safe_count"] == 1
        assert summary["safe_size"] == 1000000
        assert summary["cautious_count"] == 1
        assert summary["cautious_size"] == 500000
        print("✅ 汇总信息正确")


class TestCleaner:
    """测试清理模块"""

    def test_dry_run(self):
        """测试预览模式（不实际删除）"""
        targets = [
            CleanTarget(
                type=TargetType.NODE_MODULES,
                path="/test/node_modules",
                size=1000000,
                safety=SafetyLevel.SAFE
            ),
            CleanTarget(
                type=TargetType.PYTHON_VENV,
                path="/test/.venv",
                size=2000000,
                safety=SafetyLevel.SAFE
            ),
        ]

        result = dry_run(targets)

        assert result["total_count"] == 2
        assert result["total_size"] == 3000000
        assert len(result["targets"]) == 2
        print("✅ 预览模式正确")

    def test_clean_single_success(self):
        """测试单个目标清理（成功场景）"""
        # 创建临时目录
        temp_dir = TEST_DATA_DIR / "temp_to_delete"
        temp_dir.mkdir(exist_ok=True)
        (temp_dir / "dummy.txt").write_text("test")

        target = CleanTarget(
            type=TargetType.NODE_MODULES,
            path=str(temp_dir),
            size=100,
            safety=SafetyLevel.SAFE
        )

        success, error = clean_single(target)

        assert success is True
        assert error == ""
        assert not temp_dir.exists(), "目录应该被删除"
        print("✅ 单个目标清理成功")

    def test_clean_single_failure(self):
        """测试单个目标清理（失败场景）"""
        target = CleanTarget(
            type=TargetType.NODE_MODULES,
            path="/nonexistent/path",
            size=100,
            safety=SafetyLevel.SAFE
        )

        success, error = clean_single(target)

        assert success is False
        assert error != ""
        print(f"✅ 失败场景正确处理: {error}")


class TestModels:
    """测试数据模型"""

    def test_size_human_bytes(self):
        """测试字节转换"""
        target = CleanTarget(
            type=TargetType.NODE_MODULES,
            path="/test",
            size=500,
            safety=SafetyLevel.SAFE
        )
        assert target.size_human() == "500.0B"

    def test_size_human_kb(self):
        """测试 KB 转换"""
        target = CleanTarget(
            type=TargetType.NODE_MODULES,
            path="/test",
            size=1024 * 500,
            safety=SafetyLevel.SAFE
        )
        assert target.size_human() == "500.0KB"

    def test_size_human_mb(self):
        """测试 MB 转换"""
        target = CleanTarget(
            type=TargetType.NODE_MODULES,
            path="/test",
            size=1024 * 1024 * 100,
            safety=SafetyLevel.SAFE
        )
        assert target.size_human() == "100.0MB"

    def test_size_human_gb(self):
        """测试 GB 转换"""
        target = CleanTarget(
            type=TargetType.NODE_MODULES,
            path="/test",
            size=1024 * 1024 * 1024 * 2,
            safety=SafetyLevel.SAFE
        )
        assert target.size_human() == "2.0GB"
        print("✅ 大小转换正确")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])
