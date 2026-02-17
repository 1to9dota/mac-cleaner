"""
路径安全保护测试
验证 cleaner 模块对危险路径的拒绝机制
"""
import os
import pytest
from pathlib import Path
from core.cleaner import _validate_path, clean_single
from core.models import CleanTarget, TargetType, SafetyLevel


TEST_DATA_DIR = Path(__file__).parent.parent / "test_data"
HOME = os.path.expanduser("~")


class TestPathSecurity:
    """测试路径安全验证"""

    def test_reject_path_traversal(self):
        """测试包含 .. 的路径应被拒绝"""
        bad_path = f"{HOME}/project/../../../etc"
        with pytest.raises(ValueError, match="路径穿越"):
            _validate_path(bad_path)
        print("✅ 路径穿越被正确拒绝")

    def test_reject_symlink(self):
        """测试软链接路径应被拒绝（软链接指向 home 内部真实目录）

        这是关键安全场景：
        - 软链接本身在 home 内：绕过了「超出 home 范围」检查
        - 软链接目标也在 home 内：realpath 解析后仍在 home 内
        - 只有软链接检查能拦截这种攻击
        """
        # 创建真实目录（在 home 下）
        real_dir = Path(HOME) / ".test_real_dir_mac_cleaner"
        real_dir.mkdir(exist_ok=True)
        (real_dir / "secret.txt").write_text("重要数据")

        # 创建软链接（软链接也在 home 下，指向 home 内真实目录）
        link_path = Path(HOME) / ".test_symlink_mac_cleaner"
        if link_path.exists() or link_path.is_symlink():
            link_path.unlink()

        try:
            link_path.symlink_to(real_dir)
            # 软链接和目标都在 home 内，只有软链接检查能拦截
            with pytest.raises(ValueError, match="软链接"):
                _validate_path(str(link_path))
            print("✅ home 内软链接被正确拒绝")
        finally:
            if link_path.is_symlink():
                link_path.unlink()
            if real_dir.exists():
                import shutil
                shutil.rmtree(str(real_dir))

    def test_reject_path_outside_home(self):
        """测试 home 之外的路径应被拒绝"""
        bad_paths = [
            "/etc/passwd",
            "/tmp/some_dir",
            "/System/Library",
            "/var/log",
        ]
        for bad_path in bad_paths:
            with pytest.raises(ValueError, match="超出用户目录范围"):
                _validate_path(bad_path)
        print(f"✅ {len(bad_paths)} 个越界路径全部被拒绝")

    def test_accept_valid_home_path(self, tmp_path):
        """测试合法的 home 内路径应通过验证"""
        # 在 home 下创建真实目录（不是软链接）
        valid_dir = Path(HOME) / ".test_valid_mac_cleaner"
        valid_dir.mkdir(exist_ok=True)

        try:
            # 不应抛出异常
            _validate_path(str(valid_dir))
            print("✅ 合法路径通过验证")
        finally:
            valid_dir.rmdir()

    def test_clean_single_rejects_unsafe_path(self):
        """测试 clean_single 对不安全路径返回失败"""
        target = CleanTarget(
            type=TargetType.NODE_MODULES,
            path="/etc/passwd",
            size=0,
            safety=SafetyLevel.SAFE
        )
        success, error = clean_single(target)
        assert success is False
        assert "超出用户目录范围" in error
        print(f"✅ clean_single 拒绝越界路径：{error}")

    def test_clean_single_rejects_path_traversal(self):
        """测试 clean_single 对 .. 路径返回失败"""
        target = CleanTarget(
            type=TargetType.NODE_MODULES,
            path=f"{HOME}/test/../../../etc",
            size=0,
            safety=SafetyLevel.SAFE
        )
        success, error = clean_single(target)
        assert success is False
        assert "路径穿越" in error
        print(f"✅ clean_single 拒绝路径穿越：{error}")

    def test_clean_rejects_unsafe_targets(self):
        """测试 clean() 批量清理时跳过不安全目标"""
        from core.cleaner import clean

        targets = [
            CleanTarget(
                type=TargetType.NODE_MODULES,
                path="/etc/passwd",
                size=0,
                safety=SafetyLevel.SAFE
            ),
            CleanTarget(
                type=TargetType.PYTHON_VENV,
                path="/System/Library",
                size=0,
                safety=SafetyLevel.SAFE
            ),
        ]

        result = clean(targets)

        assert len(result["success"]) == 0
        assert len(result["failed"]) == 2
        assert result["total_freed"] == 0
        print(f"✅ 批量清理正确拒绝 {len(result['failed'])} 个不安全目标")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])
