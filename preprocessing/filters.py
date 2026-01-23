"""
滤波器模块
包含空间滤波和光谱滤波
"""
import numpy as np
from typing import Optional, Tuple
from scipy import ndimage
from scipy.signal import savgol_filter

from infrastructure.logging import get_logger

logger = get_logger("filters")


class SpatialFilter:
    """空间域滤波器"""
    
    @staticmethod
    def mean_filter(data: np.ndarray, kernel_size: int = 3) -> np.ndarray:
        """
        均值滤波
        
        Args:
            data: 输入数据 (H, W, C)
            kernel_size: 核大小
            
        Returns:
            滤波后的数据
        """
        logger.info(f"应用均值滤波, kernel_size={kernel_size}")
        result = np.zeros_like(data)
        
        for i in range(data.shape[2]):
            result[:, :, i] = ndimage.uniform_filter(data[:, :, i], size=kernel_size)
            
        return result
    
    @staticmethod
    def median_filter(data: np.ndarray, kernel_size: int = 3) -> np.ndarray:
        """
        中值滤波
        
        Args:
            data: 输入数据 (H, W, C)
            kernel_size: 核大小
            
        Returns:
            滤波后的数据
        """
        logger.info(f"应用中值滤波, kernel_size={kernel_size}")
        result = np.zeros_like(data)
        
        for i in range(data.shape[2]):
            result[:, :, i] = ndimage.median_filter(data[:, :, i], size=kernel_size)
            
        return result
    
    @staticmethod
    def gaussian_filter(data: np.ndarray, sigma: float = 1.0) -> np.ndarray:
        """
        高斯滤波
        
        Args:
            data: 输入数据 (H, W, C)
            sigma: 高斯核标准差
            
        Returns:
            滤波后的数据
        """
        logger.info(f"应用高斯滤波, sigma={sigma}")
        result = np.zeros_like(data)
        
        for i in range(data.shape[2]):
            result[:, :, i] = ndimage.gaussian_filter(data[:, :, i], sigma=sigma)
            
        return result
    
    @staticmethod
    def bilateral_filter(data: np.ndarray, sigma_spatial: float = 2.0, 
                        sigma_range: float = 0.1) -> np.ndarray:
        """
        双边滤波（保边滤波）
        
        Args:
            data: 输入数据 (H, W, C)
            sigma_spatial: 空间域标准差
            sigma_range: 值域标准差
            
        Returns:
            滤波后的数据
        """
        logger.info(f"应用双边滤波, sigma_spatial={sigma_spatial}, sigma_range={sigma_range}")
        
        try:
            from skimage.restoration import denoise_bilateral
            result = np.zeros_like(data)
            
            for i in range(data.shape[2]):
                band = data[:, :, i].astype(np.float64)
                band = (band - band.min()) / (band.max() - band.min() + 1e-10)
                result[:, :, i] = denoise_bilateral(band, sigma_spatial=sigma_spatial,
                                                    sigma_color=sigma_range)
            return result
            
        except ImportError:
            logger.warning("skimage未安装，使用高斯滤波替代")
            return SpatialFilter.gaussian_filter(data, sigma=sigma_spatial)


class SpectralFilter:
    """光谱域滤波器"""
    
    @staticmethod
    def savitzky_golay(data: np.ndarray, window_length: int = 7, 
                       polyorder: int = 2) -> np.ndarray:
        """
        Savitzky-Golay滤波
        
        Args:
            data: 输入数据 (H, W, C)
            window_length: 窗口长度（奇数）
            polyorder: 多项式阶数
            
        Returns:
            滤波后的数据
        """
        logger.info(f"应用SG滤波, window={window_length}, polyorder={polyorder}")
        
        h, w, c = data.shape
        result = data.reshape(-1, c)
        
        # 确保window_length为奇数且大于polyorder
        if window_length % 2 == 0:
            window_length += 1
        if window_length <= polyorder:
            window_length = polyorder + 2
            if window_length % 2 == 0:
                window_length += 1
                
        result = savgol_filter(result, window_length, polyorder, axis=1)
        
        return result.reshape(h, w, c)
    
    @staticmethod
    def moving_average(data: np.ndarray, window_size: int = 5) -> np.ndarray:
        """
        移动平均滤波
        
        Args:
            data: 输入数据 (H, W, C)
            window_size: 窗口大小
            
        Returns:
            滤波后的数据
        """
        logger.info(f"应用移动平均滤波, window_size={window_size}")
        
        h, w, c = data.shape
        result = data.reshape(-1, c)
        
        kernel = np.ones(window_size) / window_size
        smoothed = np.apply_along_axis(
            lambda x: np.convolve(x, kernel, mode='same'), 
            axis=1, 
            arr=result
        )
        
        return smoothed.reshape(h, w, c)
    
    @staticmethod
    def derivative(data: np.ndarray, order: int = 1) -> np.ndarray:
        """
        光谱微分
        
        Args:
            data: 输入数据 (H, W, C)
            order: 微分阶数 (1或2)
            
        Returns:
            微分后的数据
        """
        logger.info(f"计算{order}阶光谱微分")
        
        h, w, c = data.shape
        result = data.reshape(-1, c)
        
        for _ in range(order):
            result = np.diff(result, axis=1)
            # 补齐边界
            result = np.concatenate([result, result[:, -1:]], axis=1)
            
        return result.reshape(h, w, c)
    
    @staticmethod
    def continuum_removal(data: np.ndarray, wavelengths: np.ndarray) -> np.ndarray:
        """
        包络线去除
        
        Args:
            data: 输入数据 (H, W, C)
            wavelengths: 波长数组
            
        Returns:
            去除包络线后的数据
        """
        logger.info("应用包络线去除")
        
        from scipy.spatial import ConvexHull
        
        h, w, c = data.shape
        result = np.zeros_like(data)
        pixels = data.reshape(-1, c)
        
        for i in range(pixels.shape[0]):
            spectrum = pixels[i]
            
            # 构建凸包
            try:
                points = np.column_stack([wavelengths, spectrum])
                hull = ConvexHull(points)
                
                # 提取上包络线
                hull_points = points[hull.vertices]
                hull_points = hull_points[hull_points[:, 0].argsort()]
                
                # 插值得到包络线
                continuum = np.interp(wavelengths, hull_points[:, 0], hull_points[:, 1])
                
                # 去除包络线
                result.reshape(-1, c)[i] = spectrum / (continuum + 1e-10)
                
            except Exception:
                result.reshape(-1, c)[i] = spectrum
                
        return result
