"""
高光谱像素级分类模型
"""
import torch
import torch.nn as nn
from .base_model import BaseModel


class SpectralClassifier(BaseModel):
    """
    1D CNN 光谱分类器
    适用于逐像素分类任务
    """
    
    def __init__(self, in_channels: int, num_classes: int, hidden_dim: int = 128):
        """
        Args:
            in_channels: 输入光谱波段数
            num_classes: 分类类别数
            hidden_dim: 隐藏层维度
        """
        super().__init__(in_channels, num_classes)
        
        self.hidden_dim = hidden_dim
        
        # 1D 卷积层
        self.conv1 = nn.Sequential(
            nn.Conv1d(1, 32, kernel_size=7, padding=3),
            nn.BatchNorm1d(32),
            nn.ReLU(),
            nn.MaxPool1d(2)
        )
        
        self.conv2 = nn.Sequential(
            nn.Conv1d(32, 64, kernel_size=5, padding=2),
            nn.BatchNorm1d(64),
            nn.ReLU(),
            nn.MaxPool1d(2)
        )
        
        self.conv3 = nn.Sequential(
            nn.Conv1d(64, 128, kernel_size=3, padding=1),
            nn.BatchNorm1d(128),
            nn.ReLU(),
            nn.AdaptiveAvgPool1d(1)
        )
        
        # 全连接分类头
        self.classifier = nn.Sequential(
            nn.Flatten(),
            nn.Linear(128, hidden_dim),
            nn.ReLU(),
            nn.Dropout(0.5),
            nn.Linear(hidden_dim, num_classes)
        )
        
    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """
        前向传播
        
        Args:
            x: 输入张量，形状 (batch_size, in_channels) 或 (batch_size, 1, in_channels)
            
        Returns:
            输出张量，形状 (batch_size, num_classes)
        """
        # 确保输入形状为 (batch_size, 1, in_channels)
        if x.dim() == 2:
            x = x.unsqueeze(1)
            
        x = self.conv1(x)
        x = self.conv2(x)
        x = self.conv3(x)
        x = self.classifier(x)
        
        return x


class SpectralMLP(BaseModel):
    """
    多层感知机分类器
    简单但有效的光谱分类模型
    """
    
    def __init__(self, in_channels: int, num_classes: int, hidden_dims: list = None):
        """
        Args:
            in_channels: 输入光谱波段数
            num_classes: 分类类别数
            hidden_dims: 隐藏层维度列表
        """
        super().__init__(in_channels, num_classes)
        
        if hidden_dims is None:
            hidden_dims = [256, 128, 64]
            
        layers = []
        prev_dim = in_channels
        
        for dim in hidden_dims:
            layers.extend([
                nn.Linear(prev_dim, dim),
                nn.BatchNorm1d(dim),
                nn.ReLU(),
                nn.Dropout(0.3)
            ])
            prev_dim = dim
            
        layers.append(nn.Linear(prev_dim, num_classes))
        
        self.network = nn.Sequential(*layers)
        
    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """前向传播"""
        return self.network(x)


def create_example_model(in_channels: int = 200, num_classes: int = 16) -> SpectralClassifier:
    """
    创建示例模型
    
    Args:
        in_channels: 输入波段数
        num_classes: 类别数
        
    Returns:
        初始化的模型
    """
    model = SpectralClassifier(in_channels, num_classes)
    
    # 初始化权重
    for m in model.modules():
        if isinstance(m, nn.Conv1d):
            nn.init.kaiming_normal_(m.weight, mode='fan_out', nonlinearity='relu')
        elif isinstance(m, nn.BatchNorm1d):
            nn.init.constant_(m.weight, 1)
            nn.init.constant_(m.bias, 0)
        elif isinstance(m, nn.Linear):
            nn.init.xavier_uniform_(m.weight)
            if m.bias is not None:
                nn.init.constant_(m.bias, 0)
                
    return model


def save_example_model(filepath: str, in_channels: int = 200, num_classes: int = 16):
    """
    保存示例模型权重
    
    Args:
        filepath: 保存路径
        in_channels: 输入波段数
        num_classes: 类别数
    """
    model = create_example_model(in_channels, num_classes)
    
    # 保存模型状态和配置
    checkpoint = {
        'model_state_dict': model.state_dict(),
        'in_channels': in_channels,
        'num_classes': num_classes,
        'model_type': 'SpectralClassifier'
    }
    
    torch.save(checkpoint, filepath)
    print(f"示例模型已保存到: {filepath}")
