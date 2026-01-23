"""
归一化模块
"""
import numpy as np
from typing import Optional, Tuple
from enum import Enum

from infrastructure.logging import get_logger

logger = get_logger("normalization")


class NormalizationType(Enum):
    """归一化类型"""
    MINMAX = "minmax"
    ZSCORE = "zscore"
    L2 = "l2"
    SNV = "snv"  # Standard Normal Variate
    MSC = "msc"  # Multiplicative Scatter Correction


class Normalizer:
    """归一化器"""
    
    def __init__(self):
        self.fit_params = {}
        
    def fit_transform(self, data: np.ndarray, 
                      method: NormalizationType = NormalizationType.MINMAX,
                      axis: int = None) -> np.ndarray:
        """
        拟合并转换数据
        
        Args:
            data: 输入数据 (H, W, C)
            method: 归一化方法
            axis: 归一化轴 (None=全局, 2=按像素, 0,1=按波段)
            
        Returns:
            归一化后的数据
        """
        logger.info(f"应用{method.value}归一化")
        
        if method == NormalizationType.MINMAX:
            return self._minmax_normalize(data, axis)
        elif method == NormalizationType.ZSCORE:
            return self._zscore_normalize(data, axis)
        elif method == NormalizationType.L2:
            return self._l2_normalize(data)
        elif method == NormalizationType.SNV:
            return self._snv_normalize(data)
        elif method == NormalizationType.MSC:
            return self._msc_normalize(data)
        else:
            raise ValueError(f"不支持的归一化方法: {method}")
            
    def _minmax_normalize(self, data: np.ndarray, axis: int = None) -> np.ndarray:
        """Min-Max归一化到[0,1]"""
        if axis is None:
            min_val = np.nanmin(data)
            max_val = np.nanmax(data)
            self.fit_params['min'] = min_val
            self.fit_params['max'] = max_val
            return (data - min_val) / (max_val - min_val + 1e-10)
        elif axis == 2:
            # 按像素归一化
            h, w, c = data.shape
            result = data.reshape(-1, c)
            min_vals = np.nanmin(result, axis=1, keepdims=True)
            max_vals = np.nanmax(result, axis=1, keepdims=True)
            result = (result - min_vals) / (max_vals - min_vals + 1e-10)
            return result.reshape(h, w, c)
        else:
            # 按波段归一化
            min_vals = np.nanmin(data, axis=(0, 1), keepdims=True)
            max_vals = np.nanmax(data, axis=(0, 1), keepdims=True)
            self.fit_params['min'] = min_vals
            self.fit_params['max'] = max_vals
            return (data - min_vals) / (max_vals - min_vals + 1e-10)
            
    def _zscore_normalize(self, data: np.ndarray, axis: int = None) -> np.ndarray:
        """Z-Score标准化"""
        if axis is None:
            mean = np.nanmean(data)
            std = np.nanstd(data)
            self.fit_params['mean'] = mean
            self.fit_params['std'] = std
            return (data - mean) / (std + 1e-10)
        elif axis == 2:
            h, w, c = data.shape
            result = data.reshape(-1, c)
            mean = np.nanmean(result, axis=1, keepdims=True)
            std = np.nanstd(result, axis=1, keepdims=True)
            result = (result - mean) / (std + 1e-10)
            return result.reshape(h, w, c)
        else:
            mean = np.nanmean(data, axis=(0, 1), keepdims=True)
            std = np.nanstd(data, axis=(0, 1), keepdims=True)
            self.fit_params['mean'] = mean
            self.fit_params['std'] = std
            return (data - mean) / (std + 1e-10)
            
    def _l2_normalize(self, data: np.ndarray) -> np.ndarray:
        """L2归一化（按像素）"""
        h, w, c = data.shape
        result = data.reshape(-1, c)
        norms = np.linalg.norm(result, axis=1, keepdims=True)
        result = result / (norms + 1e-10)
        return result.reshape(h, w, c)
    
    def _snv_normalize(self, data: np.ndarray) -> np.ndarray:
        """Standard Normal Variate (SNV) 归一化"""
        h, w, c = data.shape
        result = data.reshape(-1, c)
        
        mean = np.mean(result, axis=1, keepdims=True)
        std = np.std(result, axis=1, keepdims=True)
        result = (result - mean) / (std + 1e-10)
        
        return result.reshape(h, w, c)
    
    def _msc_normalize(self, data: np.ndarray) -> np.ndarray:
        """Multiplicative Scatter Correction (MSC)"""
        h, w, c = data.shape
        result = data.reshape(-1, c)
        
        # 计算参考光谱（均值光谱）
        reference = np.mean(result, axis=0)
        
        # 对每个像素进行MSC校正
        for i in range(result.shape[0]):
            # 线性回归: spectrum = a * reference + b
            fit = np.polyfit(reference, result[i], 1)
            result[i] = (result[i] - fit[1]) / (fit[0] + 1e-10)
            
        return result.reshape(h, w, c)
    
    @staticmethod
    def percentile_stretch(data: np.ndarray, low: float = 2, high: float = 98) -> np.ndarray:
        """
        百分位拉伸
        
        Args:
            data: 输入数据
            low: 低百分位
            high: 高百分位
            
        Returns:
            拉伸后的数据
        """
        logger.info(f"应用百分位拉伸: {low}%-{high}%")
        
        result = data.copy().astype(np.float32)
        
        if data.ndim == 3:
            for i in range(data.shape[2]):
                band = result[:, :, i]
                valid = band[~np.isnan(band)]
                if len(valid) > 0:
                    p_low, p_high = np.percentile(valid, [low, high])
                    band = np.clip(band, p_low, p_high)
                    if p_high > p_low:
                        band = (band - p_low) / (p_high - p_low)
                    result[:, :, i] = band
        else:
            valid = result[~np.isnan(result)]
            p_low, p_high = np.percentile(valid, [low, high])
            result = np.clip(result, p_low, p_high)
            if p_high > p_low:
                result = (result - p_low) / (p_high - p_low)
                
        return result
