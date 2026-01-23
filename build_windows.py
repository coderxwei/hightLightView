#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
HighLight - Windows 构建脚本
用于将 HighLight 高光谱分析软件打包为 Windows 可执行程序

使用方法:
    python build_windows.py              # 默认文件夹模式
    python build_windows.py --mode folder    # 文件夹模式（推荐）
    python build_windows.py --mode onefile   # 单文件模式
    python build_windows.py --clean          # 仅清理构建文件
    python build_windows.py --no-upx         # 不使用UPX压缩
"""

import os
import sys

# 解决 OpenMP 库冲突问题（必须在导入其他库之前设置）
os.environ['KMP_DUPLICATE_LIB_OK'] = 'TRUE'
import shutil
import subprocess
import argparse
from pathlib import Path
from datetime import datetime


# 配置
APP_NAME = 'HighLight'
ENTRY_POINT = 'highlight_app.py'
SPEC_FILE = 'highlight.spec'
ICON_FILE = 'assets/icon.ico'


def print_banner():
    """打印横幅"""
    print("=" * 60)
    print(f"  {APP_NAME} - Windows 构建工具")
    print(f"  时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)
    print()


def check_environment():
    """检查构建环境"""
    print("[1/5] 检查构建环境...")
    
    errors = []
    warnings = []
    
    # 检查 Python 版本
    py_version = sys.version_info
    print(f"  Python 版本: {py_version.major}.{py_version.minor}.{py_version.micro}")
    if py_version < (3, 8):
        errors.append("需要 Python 3.8 或更高版本")
    
    # 检查 PyInstaller
    try:
        import PyInstaller
        print(f"  PyInstaller 版本: {PyInstaller.__version__}")
    except ImportError:
        errors.append("未安装 PyInstaller，请运行: pip install pyinstaller")
    
    # 检查入口点
    if not os.path.exists(ENTRY_POINT):
        errors.append(f"未找到入口点文件: {ENTRY_POINT}")
    else:
        print(f"  入口点: {ENTRY_POINT}")
    
    # 检查图标
    if os.path.exists(ICON_FILE):
        print(f"  图标: {ICON_FILE}")
    else:
        warnings.append(f"未找到图标文件 {ICON_FILE}，将使用默认图标")
    
    # 检查核心依赖
    core_deps = ['PyQt5', 'torch', 'numpy', 'spectral', 'h5py', 'rasterio']
    missing_deps = []
    
    for dep in core_deps:
        try:
            __import__(dep)
        except ImportError:
            missing_deps.append(dep)
    
    if missing_deps:
        errors.append(f"缺少核心依赖: {', '.join(missing_deps)}")
    else:
        print(f"  核心依赖: 已安装 ({len(core_deps)} 个)")
    
    # 输出警告
    for warning in warnings:
        print(f"  [警告] {warning}")
    
    # 检查错误
    if errors:
        print("\n[错误] 构建环境检查失败:")
        for error in errors:
            print(f"  - {error}")
        return False
    
    print("  环境检查通过!")
    return True


def clean_build():
    """清理构建目录"""
    print("\n[2/5] 清理旧的构建文件...")
    
    dirs_to_clean = ['build', 'dist', '__pycache__']
    files_to_clean = [f'{APP_NAME}.spec.bak']
    
    cleaned = 0
    
    for dir_name in dirs_to_clean:
        if os.path.isdir(dir_name):
            print(f"  删除目录: {dir_name}/")
            shutil.rmtree(dir_name)
            cleaned += 1
    
    for file_name in files_to_clean:
        if os.path.isfile(file_name):
            print(f"  删除文件: {file_name}")
            os.remove(file_name)
            cleaned += 1
    
    # 清理 .pyc 文件
    for root, dirs, files in os.walk('.'):
        # 跳过虚拟环境目录
        if 'venv' in root or '.venv' in root or 'site-packages' in root:
            continue
        for file in files:
            if file.endswith('.pyc'):
                filepath = os.path.join(root, file)
                os.remove(filepath)
                cleaned += 1
        # 删除 __pycache__ 目录
        for dir_name in dirs:
            if dir_name == '__pycache__':
                dirpath = os.path.join(root, dir_name)
                shutil.rmtree(dirpath)
                cleaned += 1
    
    print(f"  已清理 {cleaned} 个项目")


def build_with_spec(use_upx=True):
    """使用 spec 文件构建"""
    print("\n[3/5] 开始打包...")
    
    if not os.path.exists(SPEC_FILE):
        print(f"  [错误] 未找到 spec 文件: {SPEC_FILE}")
        return False
    
    # 构建命令（使用 python -m 调用以确保兼容性）
    cmd = [sys.executable, '-m', 'PyInstaller', '--clean', '--noconfirm', SPEC_FILE]
    
    if not use_upx:
        cmd.append('--noupx')
    
    print(f"  执行命令: {' '.join(cmd)}")
    print()
    
    # 执行打包
    try:
        result = subprocess.run(cmd, check=True)
        return result.returncode == 0
    except subprocess.CalledProcessError as e:
        print(f"  [错误] 打包失败: {e}")
        return False
    except FileNotFoundError:
        print("  [错误] 未找到 pyinstaller 命令，请确保已安装并在 PATH 中")
        return False


def build_onefile(use_upx=True):
    """单文件模式构建"""
    print("\n[3/5] 开始打包 (单文件模式)...")
    
    # 构建命令（使用 python -m 调用以确保兼容性）
    cmd = [
        sys.executable, '-m', 'PyInstaller',
        '--clean',
        '--noconfirm',
        '--onefile',
        '--windowed',
        '--name', APP_NAME,
        ENTRY_POINT,
    ]
    
    # 添加图标
    if os.path.exists(ICON_FILE):
        cmd.extend(['--icon', ICON_FILE])
    
    # UPX
    if not use_upx:
        cmd.append('--noupx')
    
    # 添加隐式导入
    hidden_imports = [
        'torch', 'torch.nn', 'torch.jit',
        'spectral', 'spectral.io', 'spectral.io.envi',
        'rasterio', 'rasterio._base',
        'h5py', 'scipy.ndimage',
        'PyQt5.sip',
        'matplotlib.backends.backend_qt5agg',
    ]
    
    for imp in hidden_imports:
        cmd.extend(['--hidden-import', imp])
    
    # 排除项
    excludes = ['tkinter', '_tkinter', 'IPython', 'jupyter']
    for exc in excludes:
        cmd.extend(['--exclude-module', exc])
    
    print(f"  执行命令: {' '.join(cmd[:10])}...")
    print()
    
    try:
        result = subprocess.run(cmd, check=True)
        return result.returncode == 0
    except subprocess.CalledProcessError as e:
        print(f"  [错误] 打包失败: {e}")
        return False
    except FileNotFoundError:
        print("  [错误] 未找到 pyinstaller 命令")
        return False


def verify_build(mode='folder'):
    """验证构建结果"""
    print("\n[4/5] 验证构建结果...")
    
    if mode == 'folder':
        exe_path = Path('dist') / APP_NAME / f'{APP_NAME}.exe'
        dist_dir = Path('dist') / APP_NAME
    else:
        exe_path = Path('dist') / f'{APP_NAME}.exe'
        dist_dir = Path('dist')
    
    if not exe_path.exists():
        print(f"  [错误] 未找到可执行文件: {exe_path}")
        return False
    
    # 获取文件大小
    exe_size = exe_path.stat().st_size / (1024 * 1024)  # MB
    print(f"  可执行文件: {exe_path}")
    print(f"  文件大小: {exe_size:.1f} MB")
    
    if mode == 'folder':
        # 统计文件夹总大小
        total_size = sum(f.stat().st_size for f in dist_dir.rglob('*') if f.is_file())
        total_size_mb = total_size / (1024 * 1024)
        file_count = sum(1 for _ in dist_dir.rglob('*') if _.is_file())
        print(f"  发布目录总大小: {total_size_mb:.1f} MB ({file_count} 个文件)")
    
    print("  构建验证通过!")
    return True


def print_summary(mode='folder', success=True):
    """打印构建摘要"""
    print("\n[5/5] 构建摘要")
    print("-" * 40)
    
    if not success:
        print("  状态: 失败")
        print("\n请检查上述错误信息并重试。")
        return
    
    print("  状态: 成功")
    
    if mode == 'folder':
        print(f"\n  输出目录: dist/{APP_NAME}/")
        print(f"  可执行文件: dist/{APP_NAME}/{APP_NAME}.exe")
        print(f"\n  运行程序:")
        print(f"    cd dist\\{APP_NAME}")
        print(f"    .\\{APP_NAME}.exe")
    else:
        print(f"\n  可执行文件: dist/{APP_NAME}.exe")
        print(f"\n  运行程序:")
        print(f"    .\\dist\\{APP_NAME}.exe")
    
    print(f"\n  分发说明:")
    if mode == 'folder':
        print(f"    将 dist/{APP_NAME}/ 整个目录复制到目标机器即可运行")
    else:
        print(f"    将 dist/{APP_NAME}.exe 复制到目标机器即可运行")
    
    print()


def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description=f'{APP_NAME} Windows 构建工具',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
    python build_windows.py                # 使用 spec 文件构建（推荐）
    python build_windows.py --mode folder  # 文件夹模式
    python build_windows.py --mode onefile # 单文件模式
    python build_windows.py --clean        # 仅清理构建文件
        """
    )
    
    parser.add_argument(
        '--mode',
        choices=['folder', 'onefile', 'spec'],
        default='spec',
        help='构建模式: folder=文件夹, onefile=单文件, spec=使用spec文件 (默认: spec)'
    )
    
    parser.add_argument(
        '--clean',
        action='store_true',
        help='仅清理构建文件，不进行打包'
    )
    
    parser.add_argument(
        '--no-upx',
        action='store_true',
        help='不使用 UPX 压缩'
    )
    
    parser.add_argument(
        '--skip-check',
        action='store_true',
        help='跳过环境检查'
    )
    
    args = parser.parse_args()
    
    # 切换到脚本所在目录
    script_dir = os.path.dirname(os.path.abspath(__file__))
    os.chdir(script_dir)
    
    print_banner()
    
    # 仅清理
    if args.clean:
        clean_build()
        print("\n清理完成!")
        return 0
    
    # 检查环境
    if not args.skip_check:
        if not check_environment():
            return 1
    
    # 清理旧文件
    clean_build()
    
    # 执行构建
    use_upx = not args.no_upx
    
    if args.mode == 'spec':
        success = build_with_spec(use_upx)
        mode = 'folder'  # spec 默认为文件夹模式
    elif args.mode == 'folder':
        success = build_with_spec(use_upx)
        mode = 'folder'
    else:
        success = build_onefile(use_upx)
        mode = 'onefile'
    
    # 验证结果
    if success:
        success = verify_build(mode)
    
    # 输出摘要
    print_summary(mode, success)
    
    return 0 if success else 1


if __name__ == '__main__':
    sys.exit(main())
