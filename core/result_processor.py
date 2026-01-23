"""
结果处理与可视化模块
"""
import os
import numpy as np
from typing import Optional, List, Tuple, Dict
from PIL import Image

from utils.colormap import ClassificationColormap


class ResultProcessor:
    """分类结果处理器"""
    
    def __init__(self, num_classes: int = None):
        """
        Args:
            num_classes: 类别数量
        """
        self.colormap = ClassificationColormap(num_classes)
        self.classification: Optional[np.ndarray] = None
        self.rgb_result: Optional[np.ndarray] = None
        self.probabilities: Optional[np.ndarray] = None
        
    def set_classification(self, classification: np.ndarray, 
                          probabilities: np.ndarray = None) -> None:
        """
        设置分类结果
        
        Args:
            classification: 分类结果，形状 (H, W)
            probabilities: 类别概率，形状 (H, W, num_classes)
        """
        self.classification = classification
        self.probabilities = probabilities
        self.rgb_result = self.colormap.apply_colormap(classification)
        
    def set_class_names(self, names: List[str]) -> None:
        """设置类别名称"""
        self.colormap.set_class_names(names)
        
    def get_rgb_result(self) -> np.ndarray:
        """获取伪彩色结果图像"""
        if self.rgb_result is None:
            raise ValueError("请先设置分类结果")
        return self.rgb_result
    
    def get_statistics(self) -> Dict:
        """
        获取分类统计信息
        
        Returns:
            统计信息字典
        """
        if self.classification is None:
            raise ValueError("请先设置分类结果")
            
        total_pixels = self.classification.size
        unique_classes, counts = np.unique(self.classification, return_counts=True)
        
        stats = {
            'total_pixels': total_pixels,
            'num_classes': len(unique_classes),
            'class_stats': []
        }
        
        for class_idx, count in zip(unique_classes, counts):
            class_idx = int(class_idx)
            name = (self.colormap.class_names[class_idx] 
                   if class_idx < len(self.colormap.class_names) 
                   else f"类别 {class_idx}")
            
            stats['class_stats'].append({
                'class_idx': class_idx,
                'name': name,
                'count': int(count),
                'percentage': count / total_pixels * 100,
                'color': self.colormap.get_color(class_idx)
            })
            
        return stats
    
    def get_legend_info(self) -> List[dict]:
        """获取图例信息"""
        if self.classification is None:
            raise ValueError("请先设置分类结果")
        return self.colormap.get_legend_info(self.classification)
    
    def export_result(self, filepath: str, format: str = 'png') -> None:
        """
        导出分类结果
        
        Args:
            filepath: 输出文件路径
            format: 输出格式 ('png', 'tiff', 'raw')
        """
        if self.rgb_result is None:
            raise ValueError("请先设置分类结果")
            
        if format.lower() in ['png', 'jpg', 'jpeg']:
            img = Image.fromarray(self.rgb_result)
            img.save(filepath)
            
        elif format.lower() in ['tif', 'tiff']:
            try:
                import rasterio
                from rasterio.transform import from_bounds
                
                # 转换为 (C, H, W) 格式
                data = np.transpose(self.rgb_result, (2, 0, 1))
                
                with rasterio.open(
                    filepath, 'w',
                    driver='GTiff',
                    height=data.shape[1],
                    width=data.shape[2],
                    count=3,
                    dtype=data.dtype
                ) as dst:
                    dst.write(data)
                    
            except ImportError:
                # 回退到PIL
                img = Image.fromarray(self.rgb_result)
                img.save(filepath)
                
        elif format.lower() == 'raw':
            # 保存原始分类结果
            np.save(filepath, self.classification)
            
        else:
            raise ValueError(f"不支持的格式: {format}")
            
        print(f"结果已保存到: {filepath}")
        
    def export_statistics(self, filepath: str) -> None:
        """
        导出统计信息到文本文件
        
        Args:
            filepath: 输出文件路径
        """
        stats = self.get_statistics()
        
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write("分类结果统计\n")
            f.write("=" * 50 + "\n\n")
            f.write(f"总像素数: {stats['total_pixels']}\n")
            f.write(f"类别数: {stats['num_classes']}\n\n")
            f.write("各类别统计:\n")
            f.write("-" * 50 + "\n")
            
            for cs in stats['class_stats']:
                f.write(f"  {cs['name']}: {cs['count']} 像素 ({cs['percentage']:.2f}%)\n")
                
        print(f"统计信息已保存到: {filepath}")
        
    def create_overlay(self, original_rgb: np.ndarray, alpha: float = 0.5) -> np.ndarray:
        """
        创建分类结果与原始图像的叠加
        
        Args:
            original_rgb: 原始RGB图像
            alpha: 透明度 (0-1)
            
        Returns:
            叠加后的图像
        """
        if self.rgb_result is None:
            raise ValueError("请先设置分类结果")
            
        # 确保尺寸一致
        if original_rgb.shape[:2] != self.rgb_result.shape[:2]:
            raise ValueError("原始图像与分类结果尺寸不匹配")
            
        # 混合图像
        overlay = (original_rgb.astype(np.float32) * (1 - alpha) + 
                  self.rgb_result.astype(np.float32) * alpha)
        
        return overlay.astype(np.uint8)
    
    def get_confidence_map(self) -> Optional[np.ndarray]:
        """
        获取置信度图
        
        Returns:
            置信度图，每个像素为最大类别概率
        """
        if self.probabilities is None:
            return None
            
        return np.max(self.probabilities, axis=2)
    
    def get_uncertainty_map(self) -> Optional[np.ndarray]:
        """
        获取不确定性图（基于熵）
        
        Returns:
            不确定性图
        """
        if self.probabilities is None:
            return None
            
        # 计算熵
        epsilon = 1e-10
        entropy = -np.sum(self.probabilities * np.log(self.probabilities + epsilon), axis=2)
        
        # 归一化
        max_entropy = np.log(self.probabilities.shape[2])
        uncertainty = entropy / max_entropy
        
        return uncertainty
