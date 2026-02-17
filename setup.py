"""
打包配置
安装后可通过 mac-cleaner 命令运行
"""
from setuptools import setup, find_packages

setup(
    name="mac-cleaner",
    version="0.1.0",
    description="Mac 空间清理工具 - AI 原生的磁盘空间清理助手",
    packages=find_packages(),
    install_requires=[
        "typer>=0.9.0",
        "rich>=13.0.0",
    ],
    entry_points={
        "console_scripts": [
            "mac-cleaner=cli.main:app",
        ],
    },
    python_requires=">=3.11",
)
