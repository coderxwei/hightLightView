"""
多格式高光谱数据加载器
支持 ENVI, HDF5, GeoTIFF, MAT 等格式
"""
import os
import numpy as np
from pathlib import Path
from typing import Optional, Tuple, Dict, Any


class HyperspectralDataLoader:
    """高光谱数据加载器，支持多种数据格式"""
    
    SUPPORTED_FORMATS = {
        '.hdr': 'envi',
        '.dat': 'envi',
        '.img': 'envi',
        '.h5': 'hdf5',
        '.hdf5': 'hdf5',
        '.tif': 'tiff',
        '.tiff': 'tiff',
        '.mat': 'mat'
    }
    
    def __init__(self):
        self.data: Optional[np.ndarray] = None
        self.metadata: Dict[str, Any] = {}
        self.filepath: Optional[str] = None
        self.wavelengths: Optional[np.ndarray] = None
        
    def load(self, filepath: str) -> np.ndarray:
        """
        自动识别格式并加载高光谱数据
        
        Args:
            filepath: 文件路径
            
        Returns:
            np.ndarray: 形状为 (H, W, C) 的高光谱数据数组
        """
        filepath = str(Path(filepath).resolve())
        ext = Path(filepath).suffix.lower()
        
        if ext not in self.SUPPORTED_FORMATS:
            raise ValueError(f"不支持的文件格式: {ext}。支持的格式: {list(self.SUPPORTED_FORMATS.keys())}")
        
        format_type = self.SUPPORTED_FORMATS[ext]
        
        if format_type == 'envi':
            self.data, self.metadata = self._load_envi(filepath)
        elif format_type == 'hdf5':
            self.data, self.metadata = self._load_hdf5(filepath)
        elif format_type == 'tiff':
            self.data, self.metadata = self._load_tiff(filepath)
        elif format_type == 'mat':
            self.data, self.metadata = self._load_mat(filepath)
            
        self.filepath = filepath
        
        # 尝试提取波长信息
        if 'wavelength' in self.metadata:
            self.wavelengths = np.array(self.metadata['wavelength'])
        elif 'wavelengths' in self.metadata:
            self.wavelengths = np.array(self.metadata['wavelengths'])
        else:
            # 生成默认波段索引
            self.wavelengths = np.arange(self.data.shape[2])
            
        return self.data
    
    def _load_envi(self, filepath: str) -> Tuple[np.ndarray, Dict]:
        """加载ENVI格式数据"""
        try:
            import spectral.io.envi as envi
        except ImportError:
            raise ImportError("请安装 spectral 库: pip install spectral")
        
        # 如果是.dat或.img文件，尝试找到对应的.hdr文件
        path = Path(filepath)
        if path.suffix.lower() in ['.dat', '.img']:
            hdr_path = path.with_suffix('.hdr')
            if not hdr_path.exists():
                hdr_path = Path(str(filepath) + '.hdr')
            if hdr_path.exists():
                filepath = str(hdr_path)
        
        img = envi.open(filepath)
        data = np.array(img.load())
        
        metadata = dict(img.metadata) if hasattr(img, 'metadata') else {}
        
        return data, metadata
    
    def _load_hdf5(self, filepath: str) -> Tuple[np.ndarray, Dict]:
        """加载HDF5格式数据"""
        try:
            import h5py
        except ImportError:
            raise ImportError("请安装 h5py 库: pip install h5py")
        
        with h5py.File(filepath, 'r') as f:
            # 尝试找到主数据集
            data = None
            metadata = {}
            
            def find_dataset(name, obj):
                nonlocal data
                if isinstance(obj, h5py.Dataset):
                    if len(obj.shape) == 3 and data is None:
                        data = np.array(obj)
                        
            f.visititems(find_dataset)
            
            if data is None:
                # 尝试常见的数据集名称
                common_names = ['data', 'hyperspectral', 'image', 'cube']
                for name in common_names:
                    if name in f:
                        data = np.array(f[name])
                        break
                        
            if data is None:
                # 使用第一个3D数组
                for key in f.keys():
                    if isinstance(f[key], h5py.Dataset) and len(f[key].shape) == 3:
                        data = np.array(f[key])
                        break
            
            if data is None:
                raise ValueError("无法在HDF5文件中找到高光谱数据")
            
            # 提取属性作为元数据
            for key, val in f.attrs.items():
                metadata[key] = val
                
        # 确保数据格式为 (H, W, C)
        if data.shape[0] < data.shape[2]:
            data = np.transpose(data, (1, 2, 0))
            
        return data, metadata
    
    def _load_tiff(self, filepath: str) -> Tuple[np.ndarray, Dict]:
        """加载GeoTIFF格式数据"""
        try:
            import rasterio
        except ImportError:
            raise ImportError("请安装 rasterio 库: pip install rasterio")
        
        with rasterio.open(filepath) as src:
            # rasterio 读取为 (C, H, W)，需要转换为 (H, W, C)
            data = src.read()
            data = np.transpose(data, (1, 2, 0))
            
            metadata = {
                'crs': str(src.crs) if src.crs else None,
                'transform': src.transform,
                'bounds': src.bounds,
                'count': src.count,
                'width': src.width,
                'height': src.height,
                'dtype': str(src.dtypes[0])
            }
            
        return data, metadata
    
    def _load_mat(self, filepath: str) -> Tuple[np.ndarray, Dict]:
        """加载MATLAB .mat格式数据"""
        try:
            from scipy.io import loadmat
        except ImportError:
            raise ImportError("请安装 scipy 库: pip install scipy")
        
        mat_data = loadmat(filepath)
        
        # 找到主数据数组
        data = None
        metadata = {}
        
        for key, val in mat_data.items():
            if key.startswith('__'):
                continue
            if isinstance(val, np.ndarray):
                if len(val.shape) == 3:
                    if data is None or val.size > data.size:
                        data = val
                else:
                    metadata[key] = val
                    
        if data is None:
            raise ValueError("无法在MAT文件中找到高光谱数据")
        
        # 确保数据格式为 (H, W, C)
        if data.shape[0] < data.shape[2]:
            data = np.transpose(data, (1, 2, 0))
            
        return data, metadata
    
    def get_rgb_image(self, r_band: int = None, g_band: int = None, b_band: int = None) -> np.ndarray:
        """
        生成RGB合成图像
        
        Args:
            r_band: 红色波段索引
            g_band: 绿色波段索引
            b_band: 蓝色波段索引
            
        Returns:
            np.ndarray: RGB图像 (H, W, 3)
        """
        if self.data is None:
            raise ValueError("请先加载数据")
            
        n_bands = self.data.shape[2]
        
        # 默认选择波段
        if r_band is None:
            r_band = min(int(n_bands * 0.7), n_bands - 1)
        if g_band is None:
            g_band = int(n_bands * 0.5)
        if b_band is None:
            b_band = int(n_bands * 0.3)
            
        rgb = np.stack([
            self.data[:, :, r_band],
            self.data[:, :, g_band],
            self.data[:, :, b_band]
        ], axis=-1)
        
        # 归一化到 0-255
        rgb = self._normalize_image(rgb)
        
        return rgb.astype(np.uint8)
    
    def _normalize_image(self, img: np.ndarray) -> np.ndarray:
        """归一化图像到0-255范围"""
        img = img.astype(np.float32)
        
        # 使用2%和98%分位数进行对比度拉伸
        for i in range(img.shape[2]):
            band = img[:, :, i]
            p2, p98 = np.percentile(band[~np.isnan(band)], (2, 98))
            band = np.clip(band, p2, p98)
            if p98 > p2:
                band = (band - p2) / (p98 - p2) * 255
            else:
                band = np.zeros_like(band)
            img[:, :, i] = band
            
        return img
    
    def get_pixel_spectrum(self, row: int, col: int) -> np.ndarray:
        """
        获取指定像素的光谱曲线
        
        Args:
            row: 行索引
            col: 列索引
            
        Returns:
            np.ndarray: 光谱向量
        """
        if self.data is None:
            raise ValueError("请先加载数据")
            
        return self.data[row, col, :]
    
    def get_shape(self) -> Tuple[int, int, int]:
        """获取数据形状 (H, W, C)"""
        if self.data is None:
            raise ValueError("请先加载数据")
        return self.data.shape
    
    def get_info(self) -> str:
        """获取数据信息字符串"""
        if self.data is None:
            return "未加载数据"
            
        h, w, c = self.data.shape
        dtype = self.data.dtype
        
        info = f"尺寸: {h} x {w} 像素\n"
        info += f"波段数: {c}\n"
        info += f"数据类型: {dtype}\n"
        info += f"文件: {os.path.basename(self.filepath) if self.filepath else '未知'}"
        
        return info
