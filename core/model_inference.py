"""
模型推理引擎
支持PyTorch模型的加载和批量推理
"""
import os
import numpy as np
import torch
import torch.nn as nn
from typing import Optional, Callable, Dict, Any
from pathlib import Path


class ModelInference:
    """模型推理引擎"""
    
    def __init__(self, model_path: str = None, device: str = 'auto'):
        """
        Args:
            model_path: 模型权重文件路径 (.pth/.pt)
            device: 推理设备 ('auto', 'cuda', 'cpu')
        """
        self.model: Optional[nn.Module] = None
        self.model_path = model_path
        self.config: Dict[str, Any] = {}
        
        # 设置设备
        if device == 'auto':
            self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        else:
            self.device = torch.device(device)
            
        if model_path:
            self.load_model(model_path)
            
    def load_model(self, model_path: str) -> None:
        """
        加载模型权重
        
        Args:
            model_path: 模型文件路径
        """
        if not os.path.exists(model_path):
            raise FileNotFoundError(f"模型文件不存在: {model_path}")
            
        # 加载checkpoint
        checkpoint = torch.load(model_path, map_location=self.device)
        
        # 检查是否包含模型配置
        if isinstance(checkpoint, dict):
            if 'model_state_dict' in checkpoint:
                state_dict = checkpoint['model_state_dict']
                self.config = {k: v for k, v in checkpoint.items() if k != 'model_state_dict'}
            else:
                state_dict = checkpoint
                self.config = {}
        else:
            state_dict = checkpoint
            self.config = {}
            
        # 根据配置创建模型
        model_type = self.config.get('model_type', 'SpectralClassifier')
        in_channels = self.config.get('in_channels', self._infer_in_channels(state_dict))
        num_classes = self.config.get('num_classes', self._infer_num_classes(state_dict))
        
        # 动态导入并创建模型
        from models.classifier import SpectralClassifier, SpectralMLP
        
        if model_type == 'SpectralClassifier':
            self.model = SpectralClassifier(in_channels, num_classes)
        elif model_type == 'SpectralMLP':
            self.model = SpectralMLP(in_channels, num_classes)
        else:
            # 尝试作为通用模型加载
            self.model = SpectralClassifier(in_channels, num_classes)
            
        # 加载权重
        self.model.load_state_dict(state_dict)
        self.model.to(self.device)
        self.model.eval()
        
        self.model_path = model_path
        
        print(f"模型已加载: {model_path}")
        print(f"设备: {self.device}")
        print(f"输入通道: {in_channels}, 类别数: {num_classes}")
        
    def _infer_in_channels(self, state_dict: dict) -> int:
        """从state_dict推断输入通道数"""
        for key, value in state_dict.items():
            if 'conv1' in key and 'weight' in key:
                return value.shape[2]  # Conv1d: (out, in, kernel)
            if 'network.0.weight' in key:
                return value.shape[1]  # Linear: (out, in)
        return 200  # 默认值
        
    def _infer_num_classes(self, state_dict: dict) -> int:
        """从state_dict推断类别数"""
        # 找到最后一层的输出维度
        last_linear_shape = None
        for key, value in state_dict.items():
            if 'weight' in key and len(value.shape) == 2:
                last_linear_shape = value.shape[0]
        return last_linear_shape if last_linear_shape else 16  # 默认值
        
    def set_model(self, model: nn.Module) -> None:
        """
        直接设置模型
        
        Args:
            model: PyTorch模型
        """
        self.model = model
        self.model.to(self.device)
        self.model.eval()
        
        if hasattr(model, 'in_channels'):
            self.config['in_channels'] = model.in_channels
        if hasattr(model, 'num_classes'):
            self.config['num_classes'] = model.num_classes
            
    def predict(self, data: np.ndarray, batch_size: int = 1024, 
                progress_callback: Callable[[int, int], None] = None) -> np.ndarray:
        """
        对高光谱数据进行预测
        
        Args:
            data: 高光谱数据，形状 (H, W, C)
            batch_size: 批处理大小
            progress_callback: 进度回调函数 callback(current, total)
            
        Returns:
            np.ndarray: 预测结果，形状 (H, W)，每个像素为类别索引
        """
        if self.model is None:
            raise ValueError("请先加载模型")
            
        h, w, c = data.shape
        
        # 将数据重塑为 (N, C)
        pixels = data.reshape(-1, c)
        n_pixels = pixels.shape[0]
        
        # 预测结果
        predictions = np.zeros(n_pixels, dtype=np.int32)
        
        # 分批推理
        n_batches = (n_pixels + batch_size - 1) // batch_size
        
        self.model.eval()
        with torch.no_grad():
            for i in range(n_batches):
                start_idx = i * batch_size
                end_idx = min((i + 1) * batch_size, n_pixels)
                
                batch = pixels[start_idx:end_idx]
                batch_tensor = torch.from_numpy(batch).float().to(self.device)
                
                # 预测
                outputs = self.model(batch_tensor)
                pred = torch.argmax(outputs, dim=1).cpu().numpy()
                
                predictions[start_idx:end_idx] = pred
                
                # 进度回调
                if progress_callback:
                    progress_callback(end_idx, n_pixels)
                    
        # 重塑为图像形状
        result = predictions.reshape(h, w)
        
        return result
    
    def predict_proba(self, data: np.ndarray, batch_size: int = 1024,
                      progress_callback: Callable[[int, int], None] = None) -> np.ndarray:
        """
        预测类别概率
        
        Args:
            data: 高光谱数据，形状 (H, W, C)
            batch_size: 批处理大小
            progress_callback: 进度回调函数
            
        Returns:
            np.ndarray: 概率图，形状 (H, W, num_classes)
        """
        if self.model is None:
            raise ValueError("请先加载模型")
            
        h, w, c = data.shape
        num_classes = self.config.get('num_classes', self.model.num_classes)
        
        # 将数据重塑为 (N, C)
        pixels = data.reshape(-1, c)
        n_pixels = pixels.shape[0]
        
        # 预测结果
        probabilities = np.zeros((n_pixels, num_classes), dtype=np.float32)
        
        # 分批推理
        n_batches = (n_pixels + batch_size - 1) // batch_size
        
        self.model.eval()
        with torch.no_grad():
            for i in range(n_batches):
                start_idx = i * batch_size
                end_idx = min((i + 1) * batch_size, n_pixels)
                
                batch = pixels[start_idx:end_idx]
                batch_tensor = torch.from_numpy(batch).float().to(self.device)
                
                # 预测概率
                outputs = self.model(batch_tensor)
                proba = torch.softmax(outputs, dim=1).cpu().numpy()
                
                probabilities[start_idx:end_idx] = proba
                
                if progress_callback:
                    progress_callback(end_idx, n_pixels)
                    
        # 重塑为图像形状
        result = probabilities.reshape(h, w, num_classes)
        
        return result
    
    def get_device_info(self) -> str:
        """获取设备信息"""
        if self.device.type == 'cuda':
            return f"GPU: {torch.cuda.get_device_name(0)}"
        return "CPU"
    
    def get_model_info(self) -> str:
        """获取模型信息"""
        if self.model is None:
            return "未加载模型"
            
        info = f"模型类型: {self.config.get('model_type', '未知')}\n"
        info += f"输入通道: {self.config.get('in_channels', '未知')}\n"
        info += f"类别数: {self.config.get('num_classes', '未知')}\n"
        info += f"设备: {self.get_device_info()}"
        
        return info
