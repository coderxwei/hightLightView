"""
分类分析模块
"""
import numpy as np
import torch
import torch.nn as nn
from typing import Optional, Callable, List
from datetime import datetime

from .base_analyzer import BaseAnalyzer
from infrastructure.domain.hyperspectral_data import HyperspectralData
from infrastructure.domain.analysis_result import ClassificationResult
from infrastructure.logging import get_logger

logger = get_logger("classification")


class ClassificationAnalyzer(BaseAnalyzer):
    """分类分析器"""
    
    def __init__(self):
        super().__init__("ClassificationAnalyzer")
        self.model: Optional[nn.Module] = None
        self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        self.model_config = {}
        
    def load_model(self, model_path: str) -> None:
        """
        加载模型
        
        Args:
            model_path: 模型文件路径
        """
        logger.info(f"加载模型: {model_path}")
        
        checkpoint = torch.load(model_path, map_location=self.device)
        
        if isinstance(checkpoint, dict) and 'model_state_dict' in checkpoint:
            state_dict = checkpoint['model_state_dict']
            self.model_config = {k: v for k, v in checkpoint.items() 
                               if k != 'model_state_dict'}
        else:
            state_dict = checkpoint
            self.model_config = {}
            
        # 创建模型
        model_type = self.model_config.get('model_type', 'SpectralClassifier')
        in_channels = self.model_config.get('in_channels', self._infer_in_channels(state_dict))
        num_classes = self.model_config.get('num_classes', self._infer_num_classes(state_dict))
        
        self.model_config['in_channels'] = in_channels
        self.model_config['num_classes'] = num_classes
        
        from models.classifier import SpectralClassifier, SpectralMLP
        
        if model_type == 'SpectralClassifier':
            self.model = SpectralClassifier(in_channels, num_classes)
        elif model_type == 'SpectralMLP':
            self.model = SpectralMLP(in_channels, num_classes)
        else:
            self.model = SpectralClassifier(in_channels, num_classes)
            
        self.model.load_state_dict(state_dict)
        self.model.to(self.device)
        self.model.eval()
        
        logger.info(f"模型加载完成: in_channels={in_channels}, num_classes={num_classes}")
        
    def set_model(self, model: nn.Module) -> None:
        """直接设置模型"""
        self.model = model
        self.model.to(self.device)
        self.model.eval()
        
        if hasattr(model, 'in_channels'):
            self.model_config['in_channels'] = model.in_channels
        if hasattr(model, 'num_classes'):
            self.model_config['num_classes'] = model.num_classes
            
    def _infer_in_channels(self, state_dict: dict) -> int:
        """从state_dict推断输入通道数"""
        for key, value in state_dict.items():
            if 'conv1' in key and 'weight' in key:
                return value.shape[2]
            if 'network.0.weight' in key:
                return value.shape[1]
        return 200
        
    def _infer_num_classes(self, state_dict: dict) -> int:
        """从state_dict推断类别数"""
        last_linear_shape = None
        for key, value in state_dict.items():
            if 'weight' in key and len(value.shape) == 2:
                last_linear_shape = value.shape[0]
        return last_linear_shape if last_linear_shape else 16
        
    def analyze(self, data: HyperspectralData, 
                batch_size: int = 1024,
                class_names: List[str] = None,
                **kwargs) -> ClassificationResult:
        """
        执行分类分析
        
        Args:
            data: 高光谱数据
            batch_size: 批处理大小
            class_names: 类别名称列表
            
        Returns:
            分类结果
        """
        if self.model is None:
            raise ValueError("请先加载模型")
            
        if not self.validate_input(data):
            raise ValueError("无效的输入数据")
            
        self.logger.start_analysis(f"分类分析: {data.filename}")
        start_time = datetime.now()
        
        try:
            # 预处理
            pixels = self.preprocess(data.data)
            h, w, c = data.shape
            pixels = pixels.reshape(-1, c)
            n_pixels = pixels.shape[0]
            
            # 预测
            predictions = np.zeros(n_pixels, dtype=np.int32)
            probabilities = np.zeros((n_pixels, self.model_config.get('num_classes', 16)), 
                                    dtype=np.float32)
            
            n_batches = (n_pixels + batch_size - 1) // batch_size
            
            self.model.eval()
            with torch.no_grad():
                for i in range(n_batches):
                    start_idx = i * batch_size
                    end_idx = min((i + 1) * batch_size, n_pixels)
                    
                    batch = pixels[start_idx:end_idx]
                    batch_tensor = torch.from_numpy(batch).float().to(self.device)
                    
                    outputs = self.model(batch_tensor)
                    proba = torch.softmax(outputs, dim=1).cpu().numpy()
                    pred = np.argmax(proba, axis=1)
                    
                    predictions[start_idx:end_idx] = pred
                    probabilities[start_idx:end_idx] = proba
                    
                    self._report_progress(end_idx, n_pixels)
                    
            # 重塑结果
            classification_map = predictions.reshape(h, w)
            probability_map = probabilities.reshape(h, w, -1)
            
            end_time = datetime.now()
            duration = (end_time - start_time).total_seconds()
            
            # 创建结果对象
            result = ClassificationResult(
                result_data=classification_map,
                model_name=self.model_config.get('model_type', 'Unknown'),
                model_path=self.model_config.get('model_path', ''),
                start_time=start_time,
                end_time=end_time,
                duration_seconds=duration,
                input_shape=data.shape,
                source_file=data.filepath,
                num_classes=self.model_config.get('num_classes', 16),
                class_names=class_names or [],
                probabilities=probability_map
            )
            
            self.logger.end_analysis(True, f"检测到 {result.num_classes} 个类别")
            
            return result
            
        except Exception as e:
            self.logger.log_error(e)
            self.logger.end_analysis(False, str(e))
            raise
            
    @property
    def is_ready(self) -> bool:
        """是否准备好进行分析"""
        return self.model is not None
    
    def get_model_info(self) -> str:
        """获取模型信息"""
        if self.model is None:
            return "未加载模型"
            
        info = f"模型类型: {self.model_config.get('model_type', '未知')}\n"
        info += f"输入通道: {self.model_config.get('in_channels', '未知')}\n"
        info += f"类别数: {self.model_config.get('num_classes', '未知')}\n"
        info += f"设备: {self.device}"
        
        return info
