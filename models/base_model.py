"""
模型基类定义
"""
import torch
import torch.nn as nn
from abc import ABC, abstractmethod
from typing import Optional


class BaseModel(nn.Module, ABC):
    """高光谱分类模型基类"""
    
    def __init__(self, in_channels: int, num_classes: int):
        """
        Args:
            in_channels: 输入光谱波段数
            num_classes: 分类类别数
        """
        super().__init__()
        self.in_channels = in_channels
        self.num_classes = num_classes
        
    @abstractmethod
    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """
        前向传播
        
        Args:
            x: 输入张量，形状 (batch_size, in_channels)
            
        Returns:
            输出张量，形状 (batch_size, num_classes)
        """
        pass
    
    def predict(self, x: torch.Tensor) -> torch.Tensor:
        """
        预测类别
        
        Args:
            x: 输入张量
            
        Returns:
            预测的类别索引
        """
        self.eval()
        with torch.no_grad():
            logits = self.forward(x)
            return torch.argmax(logits, dim=1)
    
    def predict_proba(self, x: torch.Tensor) -> torch.Tensor:
        """
        预测类别概率
        
        Args:
            x: 输入张量
            
        Returns:
            类别概率
        """
        self.eval()
        with torch.no_grad():
            logits = self.forward(x)
            return torch.softmax(logits, dim=1)
