"""
Mac Space Cleaner - CLI 命令行接口
提供 scan 和 clean 命令
"""
import typer
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TaskProgressColumn
from rich.status import Status
from typing import List, Optional
import sys
import os

# 添加父目录到路径，以便导入 core 模块
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# 重命名导入，避免与 Typer 命令函数同名
from core import scan as do_scan
from core import clean as do_clean
from core import dry_run as do_dry_run
from core import (
    analyze,
    get_summary,
    SafetyLevel,
    CleanTarget
)

app = typer.Typer(
    name="mac-cleaner",
    help="Mac 空间清理工具 - AI 原生的磁盘空间清理助手",
    add_completion=False
)
console = Console()


def create_targets_table(targets: List[CleanTarget], title: str = "可清理项") -> Table:
    """
    创建清理目标的 Rich 表格（按大小降序排列）

    Args:
        targets: 清理目标列表
        title: 表格标题

    Returns:
        Rich Table 对象
    """
    table = Table(title=title, show_header=True, header_style="bold magenta")
    table.add_column("类型", style="cyan", width=20)
    table.add_column("路径", style="white", no_wrap=False)
    table.add_column("大小", style="green", justify="right", width=10)
    table.add_column("安全级别", style="yellow", justify="center", width=12)

    # 按大小排序（大的在前）
    for target in sorted(targets, key=lambda t: t.size, reverse=True):
        table.add_row(
            target.type.value,
            target.path,
            target.size_human(),
            target.safety.value
        )

    return table


def _run_scan_with_status() -> List[CleanTarget]:
    """
    执行扫描，用 Rich Status 实时显示当前扫描步骤

    Returns:
        清理目标列表
    """
    with Status("[bold blue]正在扫描...[/bold blue]", console=console) as status:
        def on_progress(msg: str):
            status.update(f"[bold blue]🔍 {msg}[/bold blue]")

        targets = do_scan(on_progress=on_progress)

    return targets


def _run_clean_with_progress(targets: List[CleanTarget]) -> dict:
    """
    执行清理，用 Rich Progress 显示进度条

    Args:
        targets: 要清理的目标列表

    Returns:
        清理结果字典
    """
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TaskProgressColumn(),
        console=console
    ) as progress:
        task_id = progress.add_task("[green]清理中...", total=len(targets))

        def on_progress(current: int, total: int, target: CleanTarget):
            progress.update(task_id, completed=current)

        result = do_clean(targets, on_progress=on_progress)

    return result


@app.command()
def scan():
    """扫描可清理的磁盘空间"""
    console.print("\n[bold blue]🔍 开始扫描...[/bold blue]\n")

    # 执行扫描（带实时进度）
    targets = _run_scan_with_status()

    if not targets:
        console.print("[yellow]✨ 未发现可清理项！您的系统很干净。[/yellow]\n")
        return

    # 分析并分类
    classified = analyze(targets)
    summary = get_summary(targets)

    # 显示安全项表格
    if classified[SafetyLevel.SAFE]:
        console.print(create_targets_table(
            classified[SafetyLevel.SAFE],
            "✅ 安全项（可放心清理）"
        ))
        console.print()

    # 显示谨慎项表格
    if classified[SafetyLevel.CAUTIOUS]:
        console.print(create_targets_table(
            classified[SafetyLevel.CAUTIOUS],
            "⚠️  谨慎项（清理后可能影响性能）"
        ))
        console.print()

    # 显示高风险项表格
    if classified[SafetyLevel.DANGEROUS]:
        console.print(create_targets_table(
            classified[SafetyLevel.DANGEROUS],
            "🚫 高风险项（不建议清理）"
        ))
        console.print()

    # 显示汇总
    summary_text = (
        "📊 [bold]扫描汇总[/bold]\n\n"
        f"  总计：{summary['total_targets']} 项，{summary['total_size'] / 1024**3:.2f}GB\n\n"
        f"  ✅ 安全项：{summary['safe_count']} 项，{summary['safe_size'] / 1024**3:.2f}GB\n"
        f"  ⚠️  谨慎项：{summary['cautious_count']} 项，{summary['cautious_size'] / 1024**3:.2f}GB\n"
        f"  🚫 高风险项：{summary['dangerous_count']} 项，{summary['dangerous_size'] / 1024**3:.2f}GB\n\n"
        "💡 运行 [cyan]mac-cleaner clean[/cyan] 开始交互式清理"
    )
    console.print(Panel(summary_text, border_style="blue"))
    console.print()


@app.command()
def clean(
    dry_run: bool = typer.Option(False, "--dry-run", help="仅预览可清理项，不实际删除")
):
    """交互式清理磁盘空间"""
    if dry_run:
        console.print("\n[bold yellow]🔍 预览模式（--dry-run）：不会实际删除任何文件[/bold yellow]\n")
    else:
        console.print("\n[bold blue]🧹 开始清理流程...[/bold blue]\n")

    # 扫描（带实时进度）
    targets = _run_scan_with_status()

    if not targets:
        console.print("[yellow]✨ 未发现可清理项！您的系统很干净。[/yellow]\n")
        return

    # 分析分类
    classified = analyze(targets)
    summary = get_summary(targets)

    # 显示汇总
    console.print(f"\n[bold]发现 {summary['total_targets']} 项可清理，共 {summary['total_size'] / 1024**3:.2f}GB[/bold]\n")

    # dry-run 模式：只展示，不操作
    if dry_run:
        if classified[SafetyLevel.SAFE]:
            console.print(create_targets_table(
                classified[SafetyLevel.SAFE],
                "✅ 安全项（预览）"
            ))
            console.print()
        if classified[SafetyLevel.CAUTIOUS]:
            console.print(create_targets_table(
                classified[SafetyLevel.CAUTIOUS],
                "⚠️  谨慎项（预览）"
            ))
            console.print()
        console.print("[yellow]预览完成。去掉 --dry-run 参数即可实际清理。[/yellow]\n")
        return

    total_freed = 0
    total_cleaned = 0

    # 1. 处理安全项
    if classified[SafetyLevel.SAFE]:
        console.print(f"[green]✅ 安全项：{summary['safe_count']} 项，{summary['safe_size'] / 1024**3:.2f}GB[/green]")

        # 显示前 3 个示例
        for target in classified[SafetyLevel.SAFE][:3]:
            console.print(f"  [dim]• {target.type.value}: {target.path} ({target.size_human()})[/dim]")
        if len(classified[SafetyLevel.SAFE]) > 3:
            console.print(f"  [dim]... 还有 {len(classified[SafetyLevel.SAFE]) - 3} 项[/dim]")

        if typer.confirm("\n清理所有安全项？", default=True):
            console.print()
            result = _run_clean_with_progress(classified[SafetyLevel.SAFE])

            if result['success']:
                console.print(f"[green]✅ 成功清理 {len(result['success'])} 项，释放 {result['total_freed'] / 1024**3:.2f}GB[/green]")
                total_freed += result['total_freed']
                total_cleaned += len(result['success'])

            if result['failed']:
                console.print(f"[red]❌ {len(result['failed'])} 项清理失败：[/red]")
                for target, error in result['failed'][:5]:
                    console.print(f"  [dim]• {target.path}: {error}[/dim]")
        else:
            console.print("[yellow]跳过安全项[/yellow]")

    # 2. 处理谨慎项
    if classified[SafetyLevel.CAUTIOUS]:
        console.print(f"\n[yellow]⚠️  谨慎项：{summary['cautious_count']} 项，{summary['cautious_size'] / 1024**3:.2f}GB[/yellow]")
        console.print("[yellow]提示：清理这些项可能影响某些应用的性能（需要重新生成缓存）[/yellow]")

        # 显示前 3 个示例
        for target in classified[SafetyLevel.CAUTIOUS][:3]:
            console.print(f"  [dim]• {target.type.value}: {target.path} ({target.size_human()})[/dim]")
        if len(classified[SafetyLevel.CAUTIOUS]) > 3:
            console.print(f"  [dim]... 还有 {len(classified[SafetyLevel.CAUTIOUS]) - 3} 项[/dim]")

        if typer.confirm("\n清理谨慎项？", default=False):
            console.print()
            result = _run_clean_with_progress(classified[SafetyLevel.CAUTIOUS])

            if result['success']:
                console.print(f"[green]✅ 成功清理 {len(result['success'])} 项，释放 {result['total_freed'] / 1024**3:.2f}GB[/green]")
                total_freed += result['total_freed']
                total_cleaned += len(result['success'])

            if result['failed']:
                console.print(f"[red]❌ {len(result['failed'])} 项清理失败：[/red]")
                for target, error in result['failed'][:5]:
                    console.print(f"  [dim]• {target.path}: {error}[/dim]")
        else:
            console.print("[yellow]跳过谨慎项[/yellow]")

    # 3. 高风险项自动跳过
    if classified[SafetyLevel.DANGEROUS]:
        console.print(f"\n[red]🚫 高风险项：{summary['dangerous_count']} 项 - 自动跳过（不建议清理）[/red]")

    # 最终汇总
    if total_cleaned > 0:
        final_text = (
            "🎉 [bold green]清理完成！[/bold green]\n\n"
            f"  清理项数：{total_cleaned} 项\n"
            f"  释放空间：{total_freed / 1024**3:.2f}GB\n\n"
            "💡 运行 [cyan]mac-cleaner scan[/cyan] 重新扫描"
        )
        console.print()
        console.print(Panel(final_text, border_style="green"))
    else:
        console.print("\n[yellow]未执行任何清理操作[/yellow]")

    console.print()


@app.command()
def version():
    """显示版本信息"""
    console.print("\n[bold]Mac Space Cleaner[/bold] v0.1.0")
    console.print("AI 原生的磁盘空间清理助手\n")


if __name__ == "__main__":
    app()
