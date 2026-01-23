"""
分析结果领域模型
"""
import numpy as np
from dataclasses import dataclass, field
from typing import Optional, Dict, Any, List
from datetime import datetime
from enum import Enum


class AnalysisType(Enum):
    """分析类型"""
    CLASSIFICATION = "classification"
    ANOMALY_DETECTION = "anomaly_detection"
    SPECTRAL_UNMIXING = "spectral_unmixing"
    DIMENSION_REDUCTION = "dimension_reduction"
    CUSTOM = "custom"


@dataclass
class AnalysisResult:
    """分析结果基类"""
    
    # 结果数据
    result_data: np.ndarray
    
    # 元信息
    analysis_type: AnalysisType = AnalysisType.CUSTOM
    model_name: str = ""
    model_path: str = ""
    
    # 时间信息
    start_time: datetime = field(default_factory=datetime.now)
    end_time: Optional[datetime] = None
    duration_seconds: float = 0.0
    
    # 输入信息
    input_shape: tuple = ()
    source_file: str = ""
    
    # 其他信息
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    @property
    def shape(self) -> tuple:
        """结果形状"""
        return self.result_data.shape
    
    def get_summary(self) -> str:
        """获取摘要"""
        return f"分析类型: {self.analysis_type.value}, 耗时: {self.duration_seconds:.2f}秒"


@dataclass
class ClassificationResult(AnalysisResult):
    """分类结果"""
    
    # 分类特有属性
    num_classes: int = 0
    class_names: List[str] = field(default_factory=list)
    probabilities: Optional[np.ndarray] = None  # (H, W, num_classes)
    
    def __post_init__(self):
        self.analysis_type = AnalysisType.CLASSIFICATION
        if self.result_data is not None:
            self.num_classes = len(np.unique(self.result_data))
            
    @property
    def classification_map(self) -> np.ndarray:
        """分类图"""
        return self.result_data
    
    def get_class_counts(self) -> Dict[int, int]:
        """获取各类别像素数量"""
        unique, counts = np.unique(self.result_data, return_counts=True)
        return dict(zip(unique.tolist(), counts.tolist()))
    
    def get_class_percentages(self) -> Dict[int, float]:
        """获取各类别百分比"""
        counts = self.get_class_counts()
        total = sum(counts.values())
        return {k: v / total * 100 for k, v in counts.items()}
    
    def get_class_name(self, class_idx: int) -> str:
        """获取类别名称"""
        if class_idx < len(self.class_names):
            return self.class_names[class_idx]
        return f"类别 {class_idx}"
    
    def get_confidence_map(self) -> Optional[np.ndarray]:
        """获取置信度图"""
        if self.probabilities is not None:
            return np.max(self.probabilities, axis=2)
        return None
    
    def get_statistics(self) -> List[Dict[str, Any]]:
        """获取分类统计"""
        counts = self.get_class_counts()
        percentages = self.get_class_percentages()
        
        stats = []
        for class_idx in sorted(counts.keys()):
            stats.append({
                'class_idx': class_idx,
                'name': self.get_class_name(class_idx),
                'count': counts[class_idx],
                'percentage': percentages[class_idx]
            })
            
        return stats
    
    def get_summary(self) -> str:
        """获取摘要"""
        summary = f"分类完成\n"
        summary += f"类别数: {self.num_classes}\n"
        summary += f"耗时: {self.duration_seconds:.2f}秒\n"
        
        for stat in self.get_statistics():
            summary += f"  {stat['name']}: {stat['percentage']:.1f}%\n"
            
        return summary


@dataclass  
class AnomalyDetectionResult(AnalysisResult):
    """异常检测结果"""
    
    threshold: float = 0.0
    anomaly_score: Optional[np.ndarray] = None  # (H, W)
    
    def __post_init__(self):
        self.analysis_type = AnalysisType.ANOMALY_DETECTION
        
    @property
    def anomaly_map(self) -> np.ndarray:
        """异常图（二值）"""
        return self.result_data
    
    @property
    def num_anomalies(self) -> int:
        """异常像素数"""
        return int(np.sum(self.result_data > 0))
    
    @property
    def anomaly_ratio(self) -> float:
        """异常比例"""
        return self.num_anomalies / self.result_data.size


@dataclass
class DimensionReductionResult(AnalysisResult):
    """降维结果"""
    
    n_components: int = 0
    explained_variance_ratio: Optional[np.ndarray] = None
    components: Optional[np.ndarray] = None  # 主成分/特征向量
    
    def __post_init__(self):
        self.analysis_type = AnalysisType.DIMENSION_REDUCTION
        if self.result_data is not None:
            self.n_components = self.result_data.shape[-1]
            
    def get_component_image(self, component_idx: int) -> np.ndarray:
        """获取某一主成分图像"""
        return self.result_data[:, :, component_idx]
