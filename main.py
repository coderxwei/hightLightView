"""
HighLight - 高光谱图像分析软件
主程序入口 (兼容旧版入口，推荐使用 highlight_app.py)
"""
import sys
import os

# 添加项目根目录到路径
project_root = os.path.dirname(os.path.abspath(__file__))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

# 直接调用新的主入口
from highlight_app import main


if __name__ == '__main__':
    main()
