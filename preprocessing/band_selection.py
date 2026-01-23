"""
波段选择模块
"""
import numpy as np
from typing import List, Tuple, Optional
from enum import Enum

from infrastructure.logging import get_logger

logger = get_logger("band_selection")


class SelectionMethod(Enum):
    """波段选择方法"""
    VARIANCE = "variance"
    CORRELATION = "correlation"
    MUTUAL_INFO = "mutual_info"
    MANUAL = "manual"


class BandSelector:
    """波段选择器"""
    
    def __init__(self):
        self.selected_bands: Optional[np.ndarray] = None
        self.band_scores: Optional[np.ndarray] = None
        
    def select_by_variance(self, data: np.ndarray, n_bands: int = None, 
                          threshold: float = None) -> np.ndarray:
        """
        基于方差的波段选择
        
        Args:
            data: 输入数据 (H, W, C)
            n_bands: 选择的波段数
            threshold: 方差阈值
            
        Returns:
            选中的波段索引
        """
        logger.info("执行基于方差的波段选择")
        
        h, w, c = data.shape
        pixels = data.reshape(-1, c)
        
        # 计算每个波段的方差
        variances = np.var(pixels, axis=0)
        self.band_scores = variances
        
        if n_bands is not None:
            # 选择方差最大的n个波段
            indices = np.argsort(variances)[::-1][:n_bands]
        elif threshold is not None:
            # 选择方差大于阈值的波段
            indices = np.where(variances > threshold)[0]
        else:
            # 移除方差为0的波段
            indices = np.where(variances > 0)[0]
            
        self.selected_bands = np.sort(indices)
        logger.info(f"选择了 {len(self.selected_bands)} 个波段")
        
        return self.selected_bands
    
    def select_by_correlation(self, data: np.ndarray, 
                             threshold: float = 0.95) -> np.ndarray:
        """
        基于相关性的波段选择（去除高度相关的冗余波段）
        
        Args:
            data: 输入数据 (H, W, C)
            threshold: 相关系数阈值
            
        Returns:
            选中的波段索引
        """
        logger.info(f"执行基于相关性的波段选择, threshold={threshold}")
        
        h, w, c = data.shape
        pixels = data.reshape(-1, c)
        
        # 计算相关系数矩阵
        corr_matrix = np.corrcoef(pixels.T)
        
        # 贪婪选择
        selected = [0]
        for i in range(1, c):
            # 检查与已选波段的相关性
            max_corr = max(abs(corr_matrix[i, j]) for j in selected)
            if max_corr < threshold:
                selected.append(i)
                
        self.selected_bands = np.array(selected)
        logger.info(f"选择了 {len(self.selected_bands)} 个波段")
        
        return self.selected_bands
    
    def remove_bad_bands(self, data: np.ndarray, 
                        bad_band_ranges: List[Tuple[int, int]] = None,
                        wavelengths: np.ndarray = None,
                        bad_wavelength_ranges: List[Tuple[float, float]] = None) -> Tuple[np.ndarray, np.ndarray]:
        """
        移除坏波段（如水汽吸收波段）
        
        Args:
            data: 输入数据 (H, W, C)
            bad_band_ranges: 坏波段索引范围列表 [(start, end), ...]
            wavelengths: 波长数组
            bad_wavelength_ranges: 坏波段波长范围列表 [(start, end), ...]
            
        Returns:
            (处理后的数据, 保留的波段索引)
        """
        logger.info("移除坏波段")
        
        c = data.shape[2]
        good_bands = np.ones(c, dtype=bool)
        
        if bad_band_ranges:
            for start, end in bad_band_ranges:
                good_bands[start:end+1] = False
                
        if wavelengths is not None and bad_wavelength_ranges:
            for w_start, w_end in bad_wavelength_ranges:
                mask = (wavelengths >= w_start) & (wavelengths <= w_end)
                good_bands[mask] = False
                
        indices = np.where(good_bands)[0]
        self.selected_bands = indices
        
        logger.info(f"移除了 {c - len(indices)} 个坏波段, 保留 {len(indices)} 个波段")
        
        return data[:, :, indices], indices
    
    def select_rgb_bands(self, wavelengths: np.ndarray, 
                        target_wavelengths: Tuple[float, float, float] = (650, 550, 450)) -> Tuple[int, int, int]:
        """
        自动选择RGB波段
        
        Args:
            wavelengths: 波长数组
            target_wavelengths: 目标波长 (R, G, B)
            
        Returns:
            (R波段索引, G波段索引, B波段索引)
        """
        r_target, g_target, b_target = target_wavelengths
        
        r_band = np.argmin(np.abs(wavelengths - r_target))
        g_band = np.argmin(np.abs(wavelengths - g_target))
        b_band = np.argmin(np.abs(wavelengths - b_target))
        
        logger.info(f"选择RGB波段: R={r_band}({wavelengths[r_band]:.1f}nm), "
                   f"G={g_band}({wavelengths[g_band]:.1f}nm), "
                   f"B={b_band}({wavelengths[b_band]:.1f}nm)")
        
        return r_band, g_band, b_band
    
    def apply_selection(self, data: np.ndarray, 
                       bands: np.ndarray = None) -> np.ndarray:
        """
        应用波段选择
        
        Args:
            data: 输入数据 (H, W, C)
            bands: 波段索引数组（如果为None，使用之前选择的结果）
            
        Returns:
            选择后的数据
        """
        if bands is None:
            bands = self.selected_bands
            
        if bands is None:
            raise ValueError("没有可用的波段选择结果")
            
        return data[:, :, bands]
