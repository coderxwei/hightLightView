"""
创建示例模型权重文件
运行此脚本生成一个可用于测试的预训练模型
"""
import os
import sys

# 添加项目根目录到路径
project_root = os.path.dirname(os.path.abspath(__file__))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

import torch
from models.classifier import SpectralClassifier, save_example_model


def create_indian_pines_model():
    """
    创建适用于Indian Pines数据集的模型
    - 200个波段
    - 16个类别
    """
    save_example_model(
        filepath='example_model_indian_pines.pth',
        in_channels=200,
        num_classes=16
    )


def create_pavia_model():
    """
    创建适用于Pavia University数据集的模型
    - 103个波段
    - 9个类别
    """
    save_example_model(
        filepath='example_model_pavia.pth',
        in_channels=103,
        num_classes=9
    )


def create_custom_model(in_channels: int, num_classes: int, filename: str = None):
    """
    创建自定义配置的模型
    
    Args:
        in_channels: 输入波段数
        num_classes: 类别数
        filename: 保存文件名
    """
    if filename is None:
        filename = f'example_model_{in_channels}ch_{num_classes}cls.pth'
        
    save_example_model(
        filepath=filename,
        in_channels=in_channels,
        num_classes=num_classes
    )


def main():
    """主函数"""
    print("=" * 50)
    print("HighLight 示例模型生成工具")
    print("=" * 50)
    
    print("\n选择要创建的模型:")
    print("1. Indian Pines 模型 (200波段, 16类别)")
    print("2. Pavia University 模型 (103波段, 9类别)")
    print("3. 自定义模型")
    print("4. 创建所有预设模型")
    
    choice = input("\n请输入选项 (1-4): ").strip()
    
    if choice == '1':
        create_indian_pines_model()
    elif choice == '2':
        create_pavia_model()
    elif choice == '3':
        try:
            in_channels = int(input("输入波段数: "))
            num_classes = int(input("输入类别数: "))
            create_custom_model(in_channels, num_classes)
        except ValueError:
            print("输入无效，请输入整数")
    elif choice == '4':
        create_indian_pines_model()
        create_pavia_model()
        print("\n所有预设模型已创建完成！")
    else:
        print("无效选项")
        return
        
    print("\n模型创建完成！")
    print("您可以在软件中加载这些模型进行测试。")


if __name__ == '__main__':
    main()
