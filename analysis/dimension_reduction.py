"""
降维分析模块
"""
import numpy as np
from typing import Optional, Tuple
from datetime import datetime
from enum import Enum

from .base_analyzer import BaseAnalyzer
from infrastructure.domain.hyperspectral_data import HyperspectralData
from infrastructure.domain.analysis_result import DimensionReductionResult
from infrastructure.logging import get_logger

logger = get_logger("dimension_reduction")


class ReductionMethod(Enum):
    """降维方法"""
    PCA = "pca"
    MNF = "mnf"  # Minimum Noise Fraction
    ICA = "ica"  # Independent Component Analysis


class DimensionReducer(BaseAnalyzer):
    """降维分析器"""
    
    def __init__(self):
        super().__init__("DimensionReducer")
        self.components_ = None
        self.explained_variance_ratio_ = None
        self.mean_ = None
        
    def analyze(self, data: HyperspectralData,
                method: ReductionMethod = ReductionMethod.PCA,
                n_components: int = 10,
                **kwargs) -> DimensionReductionResult:
        """
        执行降维分析
        
        Args:
            data: 高光谱数据
            method: 降维方法
            n_components: 目标维度数
            
        Returns:
            降维结果
        """
        if not self.validate_input(data):
            raise ValueError("无效的输入数据")
            
        self.logger.start_analysis(f"降维分析 ({method.value}): {data.filename}")
        start_time = datetime.now()
        
        try:
            if method == ReductionMethod.PCA:
                reduced_data, components, variance_ratio = self._pca(
                    data.data, n_components
                )
            elif method == ReductionMethod.MNF:
                reduced_data, components, variance_ratio = self._mnf(
                    data.data, n_components
                )
            elif method == ReductionMethod.ICA:
                reduced_data, components, variance_ratio = self._ica(
                    data.data, n_components
                )
            else:
                raise ValueError(f"不支持的方法: {method}")
                
            end_time = datetime.now()
            duration = (end_time - start_time).total_seconds()
            
            result = DimensionReductionResult(
                result_data=reduced_data,
                start_time=start_time,
                end_time=end_time,
                duration_seconds=duration,
                input_shape=data.shape,
                source_file=data.filepath,
                n_components=n_components,
                explained_variance_ratio=variance_ratio,
                components=components
            )
            
            self.logger.end_analysis(True, f"降维到 {n_components} 维")
            
            return result
            
        except Exception as e:
            self.logger.log_error(e)
            self.logger.end_analysis(False, str(e))
            raise
            
    def _pca(self, data: np.ndarray, n_components: int) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """
        PCA降维
        
        Args:
            data: 输入数据 (H, W, C)
            n_components: 目标维度数
            
        Returns:
            (降维后数据, 主成分, 方差解释比例)
        """
        logger.info(f"执行PCA降维, n_components={n_components}")
        
        h, w, c = data.shape
        pixels = data.reshape(-1, c)
        
        # 中心化
        self.mean_ = np.mean(pixels, axis=0)
        centered = pixels - self.mean_
        
        # 计算协方差矩阵
        self._report_progress(1, 4)
        cov = np.cov(centered.T)
        
        # 特征值分解
        self._report_progress(2, 4)
        eigenvalues, eigenvectors = np.linalg.eigh(cov)
        
        # 按特征值降序排列
        idx = np.argsort(eigenvalues)[::-1]
        eigenvalues = eigenvalues[idx]
        eigenvectors = eigenvectors[:, idx]
        
        # 选择前n个主成分
        self._report_progress(3, 4)
        self.components_ = eigenvectors[:, :n_components]
        
        # 计算方差解释比例
        total_variance = np.sum(eigenvalues)
        self.explained_variance_ratio_ = eigenvalues[:n_components] / total_variance
        
        # 投影
        reduced = centered @ self.components_
        reduced_data = reduced.reshape(h, w, n_components)
        
        self._report_progress(4, 4)
        
        logger.info(f"累计方差解释: {np.sum(self.explained_variance_ratio_)*100:.2f}%")
        
        return reduced_data, self.components_, self.explained_variance_ratio_
    
    def _mnf(self, data: np.ndarray, n_components: int) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """
        MNF (Minimum Noise Fraction) 变换
        
        Args:
            data: 输入数据 (H, W, C)
            n_components: 目标维度数
            
        Returns:
            (降维后数据, 变换矩阵, 噪声方差比例)
        """
        logger.info(f"执行MNF变换, n_components={n_components}")
        
        h, w, c = data.shape
        pixels = data.reshape(-1, c)
        
        # 估计噪声协方差（使用差分法）
        self._report_progress(1, 5)
        noise = np.diff(data, axis=0).reshape(-1, c)
        noise_cov = np.cov(noise.T) / 2
        
        # 计算数据协方差
        self._report_progress(2, 5)
        mean = np.mean(pixels, axis=0)
        centered = pixels - mean
        data_cov = np.cov(centered.T)
        
        # 噪声白化
        self._report_progress(3, 5)
        try:
            noise_eigenvalues, noise_eigenvectors = np.linalg.eigh(noise_cov)
            noise_whitening = noise_eigenvectors @ np.diag(1.0 / np.sqrt(noise_eigenvalues + 1e-10)) @ noise_eigenvectors.T
        except:
            noise_whitening = np.eye(c)
            
        # 白化后的数据协方差
        self._report_progress(4, 5)
        whitened_cov = noise_whitening @ data_cov @ noise_whitening.T
        
        # 特征值分解
        eigenvalues, eigenvectors = np.linalg.eigh(whitened_cov)
        idx = np.argsort(eigenvalues)[::-1]
        eigenvalues = eigenvalues[idx]
        eigenvectors = eigenvectors[:, idx]
        
        # MNF变换矩阵
        mnf_transform = noise_whitening @ eigenvectors[:, :n_components]
        
        # 投影
        self._report_progress(5, 5)
        reduced = centered @ mnf_transform
        reduced_data = reduced.reshape(h, w, n_components)
        
        # 信噪比
        snr = eigenvalues[:n_components]
        
        return reduced_data, mnf_transform, snr
    
    def _ica(self, data: np.ndarray, n_components: int) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """
        ICA (Independent Component Analysis)
        
        Args:
            data: 输入数据 (H, W, C)
            n_components: 目标维度数
            
        Returns:
            (降维后数据, 混合矩阵, None)
        """
        logger.info(f"执行ICA, n_components={n_components}")
        
        try:
            from sklearn.decomposition import FastICA
            
            h, w, c = data.shape
            pixels = data.reshape(-1, c)
            
            ica = FastICA(n_components=n_components, random_state=42, max_iter=500)
            reduced = ica.fit_transform(pixels)
            
            reduced_data = reduced.reshape(h, w, n_components)
            
            return reduced_data, ica.mixing_, None
            
        except ImportError:
            logger.warning("sklearn未安装，使用PCA替代")
            return self._pca(data, n_components)
    
    def transform(self, data: np.ndarray) -> np.ndarray:
        """
        使用已拟合的变换对新数据进行降维
        
        Args:
            data: 输入数据 (H, W, C)
            
        Returns:
            降维后的数据
        """
        if self.components_ is None or self.mean_ is None:
            raise ValueError("请先执行analyze()拟合模型")
            
        h, w, c = data.shape
        pixels = data.reshape(-1, c)
        centered = pixels - self.mean_
        reduced = centered @ self.components_
        
        return reduced.reshape(h, w, -1)
    
    def inverse_transform(self, reduced_data: np.ndarray) -> np.ndarray:
        """
        逆变换
        
        Args:
            reduced_data: 降维后的数据
            
        Returns:
            重建的数据
        """
        if self.components_ is None or self.mean_ is None:
            raise ValueError("请先执行analyze()拟合模型")
            
        h, w, n = reduced_data.shape
        reduced = reduced_data.reshape(-1, n)
        reconstructed = reduced @ self.components_.T + self.mean_
        
        return reconstructed.reshape(h, w, -1)
