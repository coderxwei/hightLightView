"""
分类结果配色方案
"""
import numpy as np
from typing import List, Tuple, Optional


class ClassificationColormap:
    """分类结果配色管理器"""
    
    # 默认配色方案 (20种颜色)
    DEFAULT_COLORS = [
        (255, 0, 0),      # 红色
        (0, 255, 0),      # 绿色
        (0, 0, 255),      # 蓝色
        (255, 255, 0),    # 黄色
        (255, 0, 255),    # 品红
        (0, 255, 255),    # 青色
        (128, 0, 0),      # 深红
        (0, 128, 0),      # 深绿
        (0, 0, 128),      # 深蓝
        (128, 128, 0),    # 橄榄
        (128, 0, 128),    # 紫色
        (0, 128, 128),    # 青绿
        (255, 128, 0),    # 橙色
        (255, 0, 128),    # 玫红
        (128, 255, 0),    # 黄绿
        (0, 255, 128),    # 春绿
        (128, 0, 255),    # 紫罗兰
        (0, 128, 255),    # 天蓝
        (192, 192, 192),  # 银色
        (128, 128, 128),  # 灰色
    ]
    
    # 地物分类常用配色
    LAND_COVER_COLORS = {
        'water': (0, 0, 255),
        'vegetation': (0, 128, 0),
        'forest': (0, 64, 0),
        'grassland': (144, 238, 144),
        'cropland': (255, 255, 0),
        'urban': (255, 0, 0),
        'barren': (139, 69, 19),
        'snow': (255, 255, 255),
        'cloud': (200, 200, 200),
        'shadow': (64, 64, 64),
    }
    
    def __init__(self, num_classes: int = None, colors: List[Tuple[int, int, int]] = None):
        """
        Args:
            num_classes: 类别数量
            colors: 自定义颜色列表
        """
        if colors:
            self.colors = colors
        else:
            self.colors = self.DEFAULT_COLORS.copy()
            
        if num_classes and num_classes > len(self.colors):
            # 生成额外的颜色
            self._generate_colors(num_classes)
            
        self.class_names: List[str] = []
        
    def _generate_colors(self, num_classes: int) -> None:
        """生成足够数量的颜色"""
        np.random.seed(42)  # 固定种子保证一致性
        
        while len(self.colors) < num_classes:
            color = tuple(np.random.randint(0, 256, 3).tolist())
            if color not in self.colors:
                self.colors.append(color)
                
    def set_class_names(self, names: List[str]) -> None:
        """设置类别名称"""
        self.class_names = names
        
    def get_color(self, class_idx: int) -> Tuple[int, int, int]:
        """获取指定类别的颜色"""
        return self.colors[class_idx % len(self.colors)]
    
    def apply_colormap(self, classification: np.ndarray) -> np.ndarray:
        """
        将分类结果转换为RGB图像
        
        Args:
            classification: 分类结果数组，形状 (H, W)
            
        Returns:
            np.ndarray: RGB图像，形状 (H, W, 3)
        """
        h, w = classification.shape
        rgb = np.zeros((h, w, 3), dtype=np.uint8)
        
        unique_classes = np.unique(classification)
        
        for class_idx in unique_classes:
            mask = classification == class_idx
            color = self.get_color(int(class_idx))
            rgb[mask] = color
            
        return rgb
    
    def get_legend_info(self, classification: np.ndarray) -> List[dict]:
        """
        获取图例信息
        
        Args:
            classification: 分类结果数组
            
        Returns:
            图例信息列表
        """
        unique_classes = np.unique(classification)
        total_pixels = classification.size
        
        legend = []
        for class_idx in unique_classes:
            class_idx = int(class_idx)
            count = np.sum(classification == class_idx)
            percentage = count / total_pixels * 100
            
            name = self.class_names[class_idx] if class_idx < len(self.class_names) else f"类别 {class_idx}"
            
            legend.append({
                'class_idx': class_idx,
                'name': name,
                'color': self.get_color(class_idx),
                'count': int(count),
                'percentage': percentage
            })
            
        return legend
    
    def create_legend_image(self, classification: np.ndarray, 
                           width: int = 200, item_height: int = 25) -> np.ndarray:
        """
        创建图例图像
        
        Args:
            classification: 分类结果
            width: 图例宽度
            item_height: 每个项目高度
            
        Returns:
            图例图像
        """
        legend_info = self.get_legend_info(classification)
        height = len(legend_info) * item_height
        
        legend_img = np.ones((height, width, 3), dtype=np.uint8) * 255
        
        for i, item in enumerate(legend_info):
            y = i * item_height
            
            # 绘制颜色方块
            legend_img[y+5:y+item_height-5, 5:25] = item['color']
            
        return legend_img
