"""
高光谱数据加载器
支持 ENVI, HDF5, GeoTIFF, MAT 等格式
"""
import os
import numpy as np
from pathlib import Path
from typing import Optional, Tuple, Dict, Any

from infrastructure.domain.hyperspectral_data import HyperspectralData
from infrastructure.logging import get_logger

logger = get_logger("data_loader")


class HyperspectralDataLoader:
    """高光谱数据加载器"""
    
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
        self._current_data: Optional[HyperspectralData] = None
        
    def load(self, filepath: str) -> HyperspectralData:
        """
        加载高光谱数据
        
        Args:
            filepath: 文件路径
            
        Returns:
            HyperspectralData: 高光谱数据对象
        """
        filepath = str(Path(filepath).resolve())
        ext = Path(filepath).suffix.lower()
        
        if ext not in self.SUPPORTED_FORMATS:
            raise ValueError(f"不支持的文件格式: {ext}")
        
        format_type = self.SUPPORTED_FORMATS[ext]
        logger.info(f"加载数据: {filepath} (格式: {format_type})")
        
        if format_type == 'envi':
            data, wavelengths, metadata = self._load_envi(filepath)
        elif format_type == 'hdf5':
            data, wavelengths, metadata = self._load_hdf5(filepath)
        elif format_type == 'tiff':
            data, wavelengths, metadata = self._load_tiff(filepath)
        elif format_type == 'mat':
            data, wavelengths, metadata = self._load_mat(filepath)
        else:
            raise ValueError(f"未实现的格式: {format_type}")
            
        # 创建领域对象
        hs_data = HyperspectralData(
            data=data,
            filepath=filepath,
            filename=os.path.basename(filepath),
            format=format_type,
            wavelengths=wavelengths,
            metadata=metadata
        )
        
        self._current_data = hs_data
        logger.info(f"数据加载完成: {hs_data.shape}")
        
        return hs_data
    
    def _load_envi(self, filepath: str) -> Tuple[np.ndarray, Optional[np.ndarray], Dict]:
        """加载ENVI格式"""
        try:
            import spectral.io.envi as envi
        except ImportError:
            raise ImportError("请安装 spectral 库: pip install spectral")
        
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
        
        # 提取波长
        wavelengths = None
        if 'wavelength' in metadata:
            wavelengths = np.array([float(w) for w in metadata['wavelength']])
            
        return data, wavelengths, metadata
    
    def _load_hdf5(self, filepath: str) -> Tuple[np.ndarray, Optional[np.ndarray], Dict]:
        """加载HDF5格式"""
        try:
            import h5py
        except ImportError:
            raise ImportError("请安装 h5py 库: pip install h5py")
        
        with h5py.File(filepath, 'r') as f:
            data = None
            wavelengths = None
            metadata = {}
            
            # 查找数据集
            def find_dataset(name, obj):
                nonlocal data, wavelengths
                if isinstance(obj, h5py.Dataset):
                    if len(obj.shape) == 3 and data is None:
                        data = np.array(obj)
                    if 'wavelength' in name.lower() and wavelengths is None:
                        wavelengths = np.array(obj)
                        
            f.visititems(find_dataset)
            
            if data is None:
                common_names = ['data', 'hyperspectral', 'image', 'cube', 'hsi']
                for name in common_names:
                    if name in f:
                        data = np.array(f[name])
                        break
                        
            if data is None:
                raise ValueError("无法在HDF5文件中找到高光谱数据")
            
            for key, val in f.attrs.items():
                metadata[key] = val
                
        # 确保 (H, W, C) 格式
        if data.shape[0] < data.shape[2]:
            data = np.transpose(data, (1, 2, 0))
            
        return data, wavelengths, metadata
    
    def _load_tiff(self, filepath: str) -> Tuple[np.ndarray, Optional[np.ndarray], Dict]:
        """加载GeoTIFF格式"""
        try:
            import rasterio
        except ImportError:
            raise ImportError("请安装 rasterio 库: pip install rasterio")
        
        with rasterio.open(filepath) as src:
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
            
        return data, None, metadata
    
    def _load_mat(self, filepath: str) -> Tuple[np.ndarray, Optional[np.ndarray], Dict]:
        """加载MATLAB格式"""
        try:
            from scipy.io import loadmat
        except ImportError:
            raise ImportError("请安装 scipy 库: pip install scipy")
        
        mat_data = loadmat(filepath)
        
        data = None
        wavelengths = None
        metadata = {}
        
        for key, val in mat_data.items():
            if key.startswith('__'):
                continue
            if isinstance(val, np.ndarray):
                if len(val.shape) == 3:
                    if data is None or val.size > data.size:
                        data = val
                elif len(val.shape) == 1 and 'wavelength' in key.lower():
                    wavelengths = val.flatten()
                else:
                    metadata[key] = val
                    
        if data is None:
            raise ValueError("无法在MAT文件中找到高光谱数据")
        
        if data.shape[0] < data.shape[2]:
            data = np.transpose(data, (1, 2, 0))
            
        return data, wavelengths, metadata
    
    @property
    def current_data(self) -> Optional[HyperspectralData]:
        """当前加载的数据"""
        return self._current_data
    
    @staticmethod
    def get_supported_formats() -> str:
        """获取支持的格式过滤器字符串"""
        return (
            "所有支持格式 (*.hdr *.dat *.img *.h5 *.hdf5 *.tif *.tiff *.mat);;"
            "ENVI (*.hdr *.dat *.img);;"
            "HDF5 (*.h5 *.hdf5);;"
            "GeoTIFF (*.tif *.tiff);;"
            "MATLAB (*.mat)"
        )
