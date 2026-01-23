"""
分析器基类
"""
import numpy as np
from abc import ABC, abstractmethod
from typing import Optional, Callable, Any
from datetime import datetime

from infrastructure.domain.analysis_result import AnalysisResult
from infrastructure.domain.hyperspectral_data import HyperspectralData
from infrastructure.logging import get_logger, AnalysisLogger


class BaseAnalyzer(ABC):
    """分析器基类"""
    
    def __init__(self, name: str = "BaseAnalyzer"):
        self.name = name
        self.logger = AnalysisLogger(name)
        self._progress_callback: Optional[Callable[[int, int], None]] = None
        
    def set_progress_callback(self, callback: Callable[[int, int], None]):
        """设置进度回调"""
        self._progress_callback = callback
        
    def _report_progress(self, current: int, total: int):
        """报告进度"""
        if self._progress_callback:
            self._progress_callback(current, total)
        self.logger.log_progress(current, total)
        
    @abstractmethod
    def analyze(self, data: HyperspectralData, **kwargs) -> AnalysisResult:
        """
        执行分析
        
        Args:
            data: 高光谱数据
            **kwargs: 其他参数
            
        Returns:
            分析结果
        """
        pass
    
    def preprocess(self, data: np.ndarray) -> np.ndarray:
        """
        预处理（可被子类重写）
        
        Args:
            data: 输入数据
            
        Returns:
            预处理后的数据
        """
        return data
    
    def validate_input(self, data: HyperspectralData) -> bool:
        """
        验证输入数据
        
        Args:
            data: 高光谱数据
            
        Returns:
            是否有效
        """
        if data is None or data.data is None:
            return False
        if data.data.ndim != 3:
            return False
        return True
