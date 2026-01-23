# -*- coding: utf-8 -*-
"""
PyInstaller 运行时钩子
在程序启动的最早阶段执行，解决 OpenMP 库冲突问题
"""
import os

# 解决 OpenMP 库冲突问题（PyTorch 和 NumPy/SciPy 可能各自带有 libiomp5md.dll）
# 必须在任何 DLL 加载之前设置
os.environ['KMP_DUPLICATE_LIB_OK'] = 'TRUE'
