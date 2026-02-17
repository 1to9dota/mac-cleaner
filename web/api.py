"""
Mac Cleaner Web API
运行：python web/api.py → http://localhost:8080
"""
import os
import json
import shutil
from pathlib import Path
from typing import List

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
import uvicorn

# 添加项目根目录到路径
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from core import scanner, analyzer, cleaner
from core.models import SafetyLevel

app = FastAPI(title="Mac Space Cleaner API")

# 扫描结果缓存目录
CACHE_DIR = Path.home() / ".mac-cleaner"
CACHE_DIR.mkdir(exist_ok=True)
LAST_SCAN_FILE = CACHE_DIR / "last-scan.json"

# home 路径（两边都 realpath，防止 macOS /private/var 问题）
HOME = os.path.realpath(str(Path.home()))


# ── 安全验证 ──────────────────────────────────────

def validate_path(path: str) -> bool:
    """
    验证路径安全性（Web 层二次校验）

    规则与 core/cleaner.py 保持一致：
    1. 不含 ..
    2. 不是软链接
    3. realpath 后必须在 home 目录内
    """
    if ".." in path:
        return False
    if os.path.islink(path):
        return False
    real = os.path.realpath(path)
    # 加 os.sep 防止前缀匹配（如 /Users/foo 误匹配 /Users/foobar）
    if not real.startswith(HOME + os.sep):
        return False
    return True


# ── 请求/响应模型 ─────────────────────────────────

class CleanRequest(BaseModel):
    paths: List[str]


# ── 工具函数 ──────────────────────────────────────

def _bytes_human(size: int) -> str:
    """字节数转人类可读格式"""
    for unit in ['B', 'KB', 'MB', 'GB']:
        if size < 1024:
            return f"{size:.1f}{unit}"
        size /= 1024
    return f"{size:.1f}TB"


def _total_size_human(targets) -> str:
    """计算目标列表总大小的可读格式"""
    return _bytes_human(sum(t.size for t in targets))


# ── API 路由 ──────────────────────────────────────

@app.get("/api/status")
def get_status():
    """获取磁盘使用情况"""
    usage = shutil.disk_usage(HOME)
    return {
        "total_gb": round(usage.total / 1024**3, 1),
        "used_gb": round(usage.used / 1024**3, 1),
        "free_gb": round(usage.free / 1024**3, 1),
        "used_percent": round(usage.used / usage.total * 100),
    }


@app.post("/api/scan")
def do_scan():
    """
    触发扫描，结果持久化到 ~/.mac-cleaner/last-scan.json

    Returns:
        扫描结果列表 + 汇总信息
    """
    targets = scanner.scan()
    classified = analyzer.analyze(targets)

    # 序列化结果
    result_list = [
        {
            "type": t.type.value,
            "path": t.path,
            "size": t.size,
            "size_human": t.size_human(),
            "safety": t.safety.name.lower(),       # "safe" / "cautious" / "dangerous"
            "safety_label": t.safety.value,         # "✅ 安全" / "⚠️  谨慎" / "🚫 高风险"
        }
        for t in targets
    ]

    # 持久化扫描结果（用于 /api/clean 的路径白名单校验）
    LAST_SCAN_FILE.write_text(json.dumps(result_list, ensure_ascii=False, indent=2))

    safe_targets = classified[SafetyLevel.SAFE]
    cautious_targets = classified[SafetyLevel.CAUTIOUS]

    return {
        "targets": result_list,
        "summary": {
            "total_count": len(targets),
            "safe_count": len(safe_targets),
            "safe_size_human": _total_size_human(safe_targets),
            "cautious_count": len(cautious_targets),
            "cautious_size_human": _total_size_human(cautious_targets),
        }
    }


@app.post("/api/clean")
def do_clean(req: CleanRequest):
    """
    清理选中路径

    安全双重校验：
    1. 路径必须在上次扫描结果中（白名单）
    2. 路径必须通过安全验证（防路径穿越/软链接/越界）
    """
    if not LAST_SCAN_FILE.exists():
        raise HTTPException(status_code=400, detail="请先执行扫描")

    # 读取白名单
    scanned_paths = {
        item["path"]
        for item in json.loads(LAST_SCAN_FILE.read_text())
    }

    # 双重校验
    for path in req.paths:
        if path not in scanned_paths:
            raise HTTPException(status_code=400, detail=f"路径不在扫描结果中：{path}")
        if not validate_path(path):
            raise HTTPException(status_code=400, detail=f"路径安全校验失败：{path}")

    # 执行清理
    success, failed, freed = [], [], 0
    for path in req.paths:
        try:
            # 记录大小（删除后无法再获取）
            from core.scanner import calculate_size
            size = calculate_size(path)
            shutil.rmtree(path)
            success.append(path)
            freed += size
        except Exception as e:
            failed.append({"path": path, "error": str(e)})

    return {
        "success": success,
        "failed": failed,
        "freed_human": _bytes_human(freed),
        "freed_bytes": freed,
    }


# ── 静态文件 & 首页 ────────────────────────────────

STATIC_DIR = Path(__file__).parent / "static"
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.get("/")
def index():
    return FileResponse(str(STATIC_DIR / "index.html"))


if __name__ == "__main__":
    print("🚀 Mac Space Cleaner Web UI 启动中...")
    print("   访问 http://localhost:8080")
    uvicorn.run(app, host="127.0.0.1", port=8080, log_level="warning")
