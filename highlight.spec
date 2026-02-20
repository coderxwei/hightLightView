# -*- mode: python ; coding: utf-8 -*-
"""
HighLight - 高光谱图像分析软件
PyInstaller 打包配置文件

使用方法:
    pyinstaller highlight.spec
"""

import sys
import os
from PyInstaller.utils.hooks import collect_data_files, collect_submodules, collect_dynamic_libs

# 项目根目录
PROJECT_ROOT = os.path.dirname(os.path.abspath(SPEC))

# ============== 基本配置 ==============
APP_NAME = 'HighLight'
ENTRY_POINT = 'highlight_app.py'
ICON_PATH = os.path.join(PROJECT_ROOT, 'assets', 'icon.ico')
RUNTIME_HOOK = os.path.join(PROJECT_ROOT, 'hooks', 'runtime_hook.py')

# 检查图标是否存在
if not os.path.exists(ICON_PATH):
    ICON_PATH = None
    print(f"警告: 未找到图标文件，将使用默认图标")

# ============== 隐式导入 ==============
# PyInstaller 无法自动检测的模块
hiddenimports = [
    # PyTorch 相关
    'torch',
    'torch.nn',
    'torch.nn.functional',
    'torch.jit',
    'torch.cuda',
    'torch.backends',
    'torch.backends.cudnn',
    
    # 科学计算
    'numpy',
    'numpy.core._methods',
    'numpy.lib.format',
    'scipy',
    'scipy.ndimage',
    'scipy.signal',
    'scipy.interpolate',
    
    # 高光谱数据处理
    'spectral',
    'spectral.io',
    'spectral.io.envi',
    'spectral.io.aviris',
    'spectral.algorithms',
    
    # 地理空间数据
    'rasterio',
    'rasterio._base',
    'rasterio._io',
    'rasterio.crs',
    'rasterio.env',
    'rasterio.errors',
    'rasterio.sample',
    'rasterio.vrt',
    'rasterio.mask',
    
    # HDF5 支持
    'h5py',
    'h5py._hl',
    'h5py._hl.files',
    'h5py._hl.dataset',
    
    # 图像处理
    'PIL',
    'PIL.Image',
    'matplotlib',
    'matplotlib.pyplot',
    'matplotlib.backends.backend_qt5agg',
    'matplotlib.backends.backend_agg',
    
    # PyQt5
    'PyQt5',
    'PyQt5.QtCore',
    'PyQt5.QtGui',
    'PyQt5.QtWidgets',
    'PyQt5.sip',
    
    # 项目模块
    'ui',
    'ui.main_window',
    'ui.widgets',
    'ui.widgets.image_viewer',
    'ui.widgets.spectrum_plot',
    'core',
    'core.data_loader',
    'core.model_inference',
    'core.result_processor',
    'config',
    'config.settings',
    'models',
    'models.classifier',
    'models.base_model',
    'analysis',
    'analysis.classification',
    'analysis.base_analyzer',
    'infrastructure',
    'infrastructure.data_io',
    'infrastructure.data_io.loader',
    'infrastructure.data_io.exporter',
    'infrastructure.domain',
    'infrastructure.domain.hyperspectral_data',
    'infrastructure.domain.analysis_result',
    'infrastructure.logging',
    'infrastructure.logging.logger',
    'utils',
    'utils.colormap',
    'preprocessing',
    'preprocessing.normalization',
    'preprocessing.filters',
    'preprocessing.band_selection',
]

# 注意：不要使用 collect_submodules 收集大型库的所有子模块
# 这会导致构建非常慢且包含大量不必要的模块
# 只在必要时手动添加特定的隐式导入

# ============== 数据文件 ==============
datas = []

# 收集 matplotlib 数据文件
try:
    datas += collect_data_files('matplotlib')
except Exception as e:
    print(f"警告: 无法收集 matplotlib 数据文件: {e}")

# 收集 spectral 数据文件
try:
    datas += collect_data_files('spectral')
except Exception as e:
    print(f"警告: 无法收集 spectral 数据文件: {e}")

# 收集 rasterio 数据文件
try:
    datas += collect_data_files('rasterio')
except Exception as e:
    print(f"警告: 无法收集 rasterio 数据文件: {e}")

# 项目配置文件（如果存在）
config_dir = os.path.join(PROJECT_ROOT, 'config')
if os.path.isdir(config_dir):
    for f in os.listdir(config_dir):
        if f.endswith(('.json', '.yaml', '.yml', '.ini')):
            datas.append((os.path.join(config_dir, f), 'config'))

# ============== 二进制文件 ==============
binaries = []

# 收集 rasterio 动态库（GDAL依赖）
try:
    binaries += collect_dynamic_libs('rasterio')
except Exception as e:
    print(f"警告: 无法收集 rasterio 动态库: {e}")

# ============== 排除项 ==============
# 排除不必要的大型模块以减小体积和加快构建
excludes = [
    # Tkinter 相关
    'tkinter',
    '_tkinter',
    'tcl',
    'tk',
    'matplotlib.backends.backend_tkagg',
    'matplotlib.backends.backend_tk',
    
    # 其他 Qt 绑定（避免冲突，我们只使用 PyQt5）
    'PySide6',
    'PySide2',
    'PyQt6',
    'shiboken6',
    'shiboken2',
    
    # 开发工具
    'IPython',
    'jupyter',
    'notebook',
    'nbconvert',
    'nbformat',
    'pytest',
    'sphinx',
    'docutils',
    
    # TensorBoard
    'tensorboard',
    'torch.utils.tensorboard',
    
    # 测试模块（大幅减少体积）
    'torch.testing',
    'scipy.testing',
    'numpy.testing',
    'h5py.tests',
    'matplotlib.testing',
    'PIL.tests',
    
    # 不需要的大型库
    'skimage',           # scikit-image
    'sklearn',           # scikit-learn
    'astropy',
    'panel',
    'plotly',
    'bokeh',
    'altair',
    'sympy',
    'ipympl',
    'intake',
    
    # 其他不需要的模块
    'PyQt5.QtWebEngine',
    'PyQt5.QtWebEngineWidgets',
    'PyQt5.QtWebEngineCore',
    'PyQt5.QtQuick',
    'PyQt5.QtQuickWidgets',
    'PyQt5.QtQml',
]

# ============== Analysis ==============
a = Analysis(
    [ENTRY_POINT],
    pathex=[PROJECT_ROOT],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[RUNTIME_HOOK],  # 运行时钩子，解决 OpenMP 库冲突
    excludes=excludes,
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=None,
    noarchive=False,
)

# ============== PYZ ==============
pyz = PYZ(a.pure, a.zipped_data, cipher=None)

# ============== EXE ==============
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,  # 文件夹模式
    name=APP_NAME,
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,  # 使用UPX压缩
    console=False,  # GUI模式，不显示控制台
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=ICON_PATH,
)

# ============== COLLECT ==============
coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name=APP_NAME,
)

# ============== 单文件模式（可选，取消注释使用） ==============
# 注意：单文件模式会使首次启动变慢，因为需要解压所有文件
# 如需单文件模式，将上面的 exe 替换为以下配置：
#
# exe_onefile = EXE(
#     pyz,
#     a.scripts,
#     a.binaries,
#     a.zipfiles,
#     a.datas,
#     [],
#     name=APP_NAME,
#     debug=False,
#     bootloader_ignore_signals=False,
#     strip=False,
#     upx=True,
#     upx_exclude=[],
#     runtime_tmpdir=None,
#     console=False,
#     disable_windowed_traceback=False,
#     argv_emulation=False,
#     target_arch=None,
#     codesign_identity=None,
#     entitlements_file=None,
#     icon=ICON_PATH,
# )
