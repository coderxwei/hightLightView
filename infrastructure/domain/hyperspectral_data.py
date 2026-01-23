"""
高光谱数据领域模型
"""
import numpy as np
from dataclasses import dataclass, field
from typing import Optional, Dict, Any, Tuple
from datetime import datetime


@dataclass
class HyperspectralData:
    """高光谱数据领域模型"""
    
    # 核心数据
    data: np.ndarray  # 形状 (H, W, C)
    
    # 元数据
    filepath: str = ""
    filename: str = ""
    format: str = ""  # envi, hdf5, tiff, mat
    
    # 光谱信息
    wavelengths: Optional[np.ndarray] = None
    wavelength_unit: str = "nm"
    
    # 空间信息
    height: int = 0
    width: int = 0
    num_bands: int = 0
    
    # 地理信息（可选）
    crs: Optional[str] = None
    transform: Optional[Any] = None
    bounds: Optional[Tuple[float, float, float, float]] = None
    
    # 其他元数据
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    # 时间戳
    load_time: datetime = field(default_factory=datetime.now)
    
    def __post_init__(self):
        """初始化后处理"""
        if self.data is not None:
            self.height, self.width, self.num_bands = self.data.shape
            
        if self.wavelengths is None:
            self.wavelengths = np.arange(self.num_bands)
            
    @property
    def shape(self) -> Tuple[int, int, int]:
        """数据形状"""
        return self.height, self.width, self.num_bands
    
    @property
    def total_pixels(self) -> int:
        """总像素数"""
        return self.height * self.width
    
    @property
    def dtype(self) -> np.dtype:
        """数据类型"""
        return self.data.dtype
    
    def get_pixel_spectrum(self, row: int, col: int) -> np.ndarray:
        """获取像素光谱"""
        return self.data[row, col, :]
    
    def get_band(self, band_idx: int) -> np.ndarray:
        """获取单波段图像"""
        return self.data[:, :, band_idx]
    
    def get_rgb(self, r_band: int, g_band: int, b_band: int) -> np.ndarray:
        """获取RGB合成图像"""
        return np.stack([
            self.data[:, :, r_band],
            self.data[:, :, g_band],
            self.data[:, :, b_band]
        ], axis=-1)
    
    def get_subset(self, row_start: int, row_end: int, 
                   col_start: int, col_end: int) -> 'HyperspectralData':
        """获取空间子集"""
        subset_data = self.data[row_start:row_end, col_start:col_end, :]
        return HyperspectralData(
            data=subset_data,
            wavelengths=self.wavelengths.copy() if self.wavelengths is not None else None,
            wavelength_unit=self.wavelength_unit,
            metadata=self.metadata.copy()
        )
    
    def get_band_subset(self, band_indices: np.ndarray) -> 'HyperspectralData':
        """获取波段子集"""
        subset_data = self.data[:, :, band_indices]
        subset_wavelengths = self.wavelengths[band_indices] if self.wavelengths is not None else None
        return HyperspectralData(
            data=subset_data,
            wavelengths=subset_wavelengths,
            wavelength_unit=self.wavelength_unit,
            metadata=self.metadata.copy()
        )
    
    def to_2d(self) -> np.ndarray:
        """转换为2D数组 (N, C)"""
        return self.data.reshape(-1, self.num_bands)
    
    def get_statistics(self) -> Dict[str, Any]:
        """获取统计信息"""
        return {
            'shape': self.shape,
            'dtype': str(self.dtype),
            'min': float(np.nanmin(self.data)),
            'max': float(np.nanmax(self.data)),
            'mean': float(np.nanmean(self.data)),
            'std': float(np.nanstd(self.data)),
            'has_nan': bool(np.any(np.isnan(self.data))),
            'has_inf': bool(np.any(np.isinf(self.data)))
        }
    
    def get_info_string(self) -> str:
        """获取信息字符串"""
        info = f"文件: {self.filename}\n"
        info += f"格式: {self.format}\n"
        info += f"尺寸: {self.height} x {self.width} 像素\n"
        info += f"波段数: {self.num_bands}\n"
        info += f"数据类型: {self.dtype}\n"
        
        if self.wavelengths is not None and len(self.wavelengths) > 0:
            info += f"波长范围: {self.wavelengths[0]:.1f} - {self.wavelengths[-1]:.1f} {self.wavelength_unit}\n"
            
        return info
