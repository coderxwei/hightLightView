"""
异常检测模块
"""
import numpy as np
from typing import Optional, Tuple
from datetime import datetime
from enum import Enum

from .base_analyzer import BaseAnalyzer
from infrastructure.domain.hyperspectral_data import HyperspectralData
from infrastructure.domain.analysis_result import AnomalyDetectionResult
from infrastructure.logging import get_logger

logger = get_logger("anomaly_detection")


class AnomalyMethod(Enum):
    """异常检测方法"""
    RX = "rx"  # Reed-Xiaoli
    MAHALANOBIS = "mahalanobis"
    LOCAL_RX = "local_rx"
    PCA_BASED = "pca_based"


class AnomalyDetector(BaseAnalyzer):
    """异常检测器"""
    
    def __init__(self):
        super().__init__("AnomalyDetector")
        
    def analyze(self, data: HyperspectralData,
                method: AnomalyMethod = AnomalyMethod.RX,
                threshold: float = None,
                **kwargs) -> AnomalyDetectionResult:
        """
        执行异常检测
        
        Args:
            data: 高光谱数据
            method: 检测方法
            threshold: 异常阈值
            
        Returns:
            异常检测结果
        """
        if not self.validate_input(data):
            raise ValueError("无效的输入数据")
            
        self.logger.start_analysis(f"异常检测 ({method.value}): {data.filename}")
        start_time = datetime.now()
        
        try:
            if method == AnomalyMethod.RX:
                anomaly_score = self._rx_detector(data.data)
            elif method == AnomalyMethod.MAHALANOBIS:
                anomaly_score = self._mahalanobis_detector(data.data)
            elif method == AnomalyMethod.LOCAL_RX:
                window_size = kwargs.get('window_size', 15)
                anomaly_score = self._local_rx_detector(data.data, window_size)
            elif method == AnomalyMethod.PCA_BASED:
                n_components = kwargs.get('n_components', 3)
                anomaly_score = self._pca_detector(data.data, n_components)
            else:
                raise ValueError(f"不支持的方法: {method}")
                
            # 确定阈值
            if threshold is None:
                # 使用统计方法确定阈值
                threshold = np.mean(anomaly_score) + 3 * np.std(anomaly_score)
                
            # 生成二值异常图
            anomaly_map = (anomaly_score > threshold).astype(np.uint8)
            
            end_time = datetime.now()
            duration = (end_time - start_time).total_seconds()
            
            result = AnomalyDetectionResult(
                result_data=anomaly_map,
                start_time=start_time,
                end_time=end_time,
                duration_seconds=duration,
                input_shape=data.shape,
                source_file=data.filepath,
                threshold=threshold,
                anomaly_score=anomaly_score
            )
            
            self.logger.end_analysis(True, f"检测到 {result.num_anomalies} 个异常像素")
            
            return result
            
        except Exception as e:
            self.logger.log_error(e)
            self.logger.end_analysis(False, str(e))
            raise
            
    def _rx_detector(self, data: np.ndarray) -> np.ndarray:
        """
        RX异常检测器
        
        Args:
            data: 输入数据 (H, W, C)
            
        Returns:
            异常分数图 (H, W)
        """
        logger.info("执行RX异常检测")
        
        h, w, c = data.shape
        pixels = data.reshape(-1, c)
        n_pixels = pixels.shape[0]
        
        # 计算均值和协方差
        mean = np.mean(pixels, axis=0)
        cov = np.cov(pixels.T)
        
        # 计算协方差逆矩阵
        try:
            cov_inv = np.linalg.inv(cov)
        except np.linalg.LinAlgError:
            cov_inv = np.linalg.pinv(cov)
            
        # 计算RX分数
        centered = pixels - mean
        rx_scores = np.zeros(n_pixels)
        
        batch_size = 1000
        n_batches = (n_pixels + batch_size - 1) // batch_size
        
        for i in range(n_batches):
            start = i * batch_size
            end = min((i + 1) * batch_size, n_pixels)
            batch = centered[start:end]
            
            # RX = (x-μ)^T * Σ^(-1) * (x-μ)
            rx_scores[start:end] = np.sum(batch @ cov_inv * batch, axis=1)
            
            self._report_progress(end, n_pixels)
            
        return rx_scores.reshape(h, w)
    
    def _mahalanobis_detector(self, data: np.ndarray) -> np.ndarray:
        """马氏距离异常检测"""
        logger.info("执行马氏距离异常检测")
        
        h, w, c = data.shape
        pixels = data.reshape(-1, c)
        
        mean = np.mean(pixels, axis=0)
        cov = np.cov(pixels.T)
        
        try:
            cov_inv = np.linalg.inv(cov)
        except np.linalg.LinAlgError:
            cov_inv = np.linalg.pinv(cov)
            
        centered = pixels - mean
        mahal = np.sqrt(np.sum(centered @ cov_inv * centered, axis=1))
        
        return mahal.reshape(h, w)
    
    def _local_rx_detector(self, data: np.ndarray, window_size: int = 15) -> np.ndarray:
        """局部RX异常检测"""
        logger.info(f"执行局部RX异常检测, window_size={window_size}")
        
        h, w, c = data.shape
        half_win = window_size // 2
        rx_scores = np.zeros((h, w))
        
        total = h * w
        count = 0
        
        for i in range(h):
            for j in range(w):
                # 提取局部窗口
                i_start = max(0, i - half_win)
                i_end = min(h, i + half_win + 1)
                j_start = max(0, j - half_win)
                j_end = min(w, j + half_win + 1)
                
                local_data = data[i_start:i_end, j_start:j_end, :]
                local_pixels = local_data.reshape(-1, c)
                
                # 计算局部统计量
                mean = np.mean(local_pixels, axis=0)
                cov = np.cov(local_pixels.T)
                
                try:
                    cov_inv = np.linalg.inv(cov + 1e-6 * np.eye(c))
                except:
                    cov_inv = np.linalg.pinv(cov)
                    
                # 计算当前像素的RX分数
                pixel = data[i, j, :] - mean
                rx_scores[i, j] = pixel @ cov_inv @ pixel
                
                count += 1
                if count % 1000 == 0:
                    self._report_progress(count, total)
                    
        return rx_scores
    
    def _pca_detector(self, data: np.ndarray, n_components: int = 3) -> np.ndarray:
        """基于PCA的异常检测"""
        logger.info(f"执行PCA异常检测, n_components={n_components}")
        
        h, w, c = data.shape
        pixels = data.reshape(-1, c)
        
        # PCA降维
        mean = np.mean(pixels, axis=0)
        centered = pixels - mean
        
        cov = np.cov(centered.T)
        eigenvalues, eigenvectors = np.linalg.eigh(cov)
        
        # 选择主成分
        idx = np.argsort(eigenvalues)[::-1]
        eigenvectors = eigenvectors[:, idx]
        
        # 投影到主成分空间
        principal_components = eigenvectors[:, :n_components]
        projected = centered @ principal_components
        
        # 重建
        reconstructed = projected @ principal_components.T
        
        # 重建误差作为异常分数
        reconstruction_error = np.sum((centered - reconstructed) ** 2, axis=1)
        
        return reconstruction_error.reshape(h, w)
