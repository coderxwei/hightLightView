"""
数据导出模块
"""
import os
import numpy as np
from typing import Optional, Dict, Any
from PIL import Image

from infrastructure.domain.analysis_result import AnalysisResult, ClassificationResult
from infrastructure.logging import get_logger

logger = get_logger("exporter")


class DataExporter:
    """数据导出器"""
    
    def __init__(self):
        pass
    
    def export_classification_result(
        self, 
        result: ClassificationResult,
        rgb_image: np.ndarray,
        filepath: str,
        format: str = 'png',
        colormap: 'ClassificationColormap' = None
    ) -> None:
        """
        导出分类结果
        
        Args:
            result: 分类结果
            rgb_image: RGB伪彩色图像
            filepath: 输出路径
            format: 输出格式
            colormap: 配色方案
        """
        logger.info(f"导出分类结果: {filepath}")
        
        if format.lower() in ['png', 'jpg', 'jpeg']:
            self._export_image(rgb_image, filepath)
        elif format.lower() in ['tif', 'tiff']:
            self._export_geotiff(rgb_image, filepath)
        elif format.lower() == 'npy':
            self._export_numpy(result.classification_map, filepath)
        else:
            raise ValueError(f"不支持的导出格式: {format}")
            
        logger.info("导出完成")
        
    def _export_image(self, image: np.ndarray, filepath: str) -> None:
        """导出为普通图像"""
        if image.dtype != np.uint8:
            image = image.astype(np.uint8)
        img = Image.fromarray(image)
        img.save(filepath)
        
    def _export_geotiff(self, image: np.ndarray, filepath: str) -> None:
        """导出为GeoTIFF"""
        try:
            import rasterio
            
            if image.ndim == 2:
                image = image[np.newaxis, :, :]
            elif image.ndim == 3:
                image = np.transpose(image, (2, 0, 1))
                
            with rasterio.open(
                filepath, 'w',
                driver='GTiff',
                height=image.shape[1],
                width=image.shape[2],
                count=image.shape[0],
                dtype=image.dtype
            ) as dst:
                dst.write(image)
                
        except ImportError:
            # 回退到PIL
            self._export_image(image, filepath)
            
    def _export_numpy(self, data: np.ndarray, filepath: str) -> None:
        """导出为Numpy数组"""
        np.save(filepath, data)
        
    def export_statistics(
        self, 
        result: ClassificationResult,
        filepath: str
    ) -> None:
        """
        导出统计信息
        
        Args:
            result: 分类结果
            filepath: 输出路径
        """
        logger.info(f"导出统计信息: {filepath}")
        
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write("=" * 50 + "\n")
            f.write("高光谱分类结果统计报告\n")
            f.write("=" * 50 + "\n\n")
            
            f.write(f"源文件: {result.source_file}\n")
            f.write(f"模型: {result.model_name}\n")
            f.write(f"分析时间: {result.start_time.strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"耗时: {result.duration_seconds:.2f} 秒\n\n")
            
            f.write("-" * 50 + "\n")
            f.write("分类统计\n")
            f.write("-" * 50 + "\n\n")
            
            f.write(f"图像尺寸: {result.shape[0]} x {result.shape[1]}\n")
            f.write(f"总像素数: {result.shape[0] * result.shape[1]:,}\n")
            f.write(f"类别数: {result.num_classes}\n\n")
            
            f.write("各类别统计:\n")
            for stat in result.get_statistics():
                f.write(f"  {stat['name']}: {stat['count']:,} 像素 ({stat['percentage']:.2f}%)\n")
                
        logger.info("统计信息导出完成")
        
    def export_spectrum_plot(
        self,
        spectrum: np.ndarray,
        wavelengths: np.ndarray,
        filepath: str,
        title: str = "光谱曲线"
    ) -> None:
        """
        导出光谱曲线图
        
        Args:
            spectrum: 光谱数据
            wavelengths: 波长数组
            filepath: 输出路径
            title: 图表标题
        """
        import matplotlib.pyplot as plt
        
        plt.figure(figsize=(10, 6))
        plt.plot(wavelengths, spectrum, 'b-', linewidth=1.5)
        plt.xlabel('波长 (nm)')
        plt.ylabel('反射率/DN值')
        plt.title(title)
        plt.grid(True, alpha=0.3)
        plt.tight_layout()
        plt.savefig(filepath, dpi=150, bbox_inches='tight')
        plt.close()
        
        logger.info(f"光谱曲线已导出: {filepath}")
