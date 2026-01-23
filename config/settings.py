"""
全局配置管理
"""
import os
import json
from pathlib import Path
from dataclasses import dataclass, field, asdict
from typing import Optional, List, Dict, Any


@dataclass
class UISettings:
    """UI配置"""
    window_width: int = 1400
    window_height: int = 900
    theme: str = "Fusion"
    font_family: str = "Microsoft YaHei"
    font_size: int = 9
    recent_files_limit: int = 10


@dataclass
class AnalysisSettings:
    """分析配置"""
    default_batch_size: int = 1024
    use_gpu: bool = True
    default_device: str = "auto"  # auto, cuda, cpu
    num_workers: int = 4


@dataclass
class PreprocessingSettings:
    """预处理配置"""
    default_normalization: str = "minmax"  # minmax, zscore, none
    remove_bad_bands: bool = True
    bad_band_threshold: float = 0.1


@dataclass
class ExportSettings:
    """导出配置"""
    default_format: str = "png"
    dpi: int = 150
    include_legend: bool = True
    include_statistics: bool = True


@dataclass
class Settings:
    """全局配置"""
    ui: UISettings = field(default_factory=UISettings)
    analysis: AnalysisSettings = field(default_factory=AnalysisSettings)
    preprocessing: PreprocessingSettings = field(default_factory=PreprocessingSettings)
    export: ExportSettings = field(default_factory=ExportSettings)
    
    # 路径配置
    data_dir: str = ""
    model_dir: str = ""
    output_dir: str = ""
    recent_files: List[str] = field(default_factory=list)
    recent_models: List[str] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Settings':
        """从字典创建"""
        settings = cls()
        
        if 'ui' in data:
            settings.ui = UISettings(**data['ui'])
        if 'analysis' in data:
            settings.analysis = AnalysisSettings(**data['analysis'])
        if 'preprocessing' in data:
            settings.preprocessing = PreprocessingSettings(**data['preprocessing'])
        if 'export' in data:
            settings.export = ExportSettings(**data['export'])
            
        for key in ['data_dir', 'model_dir', 'output_dir', 'recent_files', 'recent_models']:
            if key in data:
                setattr(settings, key, data[key])
                
        return settings
    
    def save(self, filepath: str = None):
        """保存配置到文件"""
        if filepath is None:
            filepath = self._get_default_config_path()
            
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(self.to_dict(), f, indent=2, ensure_ascii=False)
            
    @classmethod
    def load(cls, filepath: str = None) -> 'Settings':
        """从文件加载配置"""
        if filepath is None:
            filepath = cls._get_default_config_path()
            
        if os.path.exists(filepath):
            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)
            return cls.from_dict(data)
        
        return cls()
    
    @staticmethod
    def _get_default_config_path() -> str:
        """获取默认配置文件路径"""
        app_data = os.getenv('APPDATA', os.path.expanduser('~'))
        return os.path.join(app_data, 'HighLight', 'config.json')
    
    def add_recent_file(self, filepath: str):
        """添加最近文件"""
        if filepath in self.recent_files:
            self.recent_files.remove(filepath)
        self.recent_files.insert(0, filepath)
        self.recent_files = self.recent_files[:self.ui.recent_files_limit]
        
    def add_recent_model(self, filepath: str):
        """添加最近模型"""
        if filepath in self.recent_models:
            self.recent_models.remove(filepath)
        self.recent_models.insert(0, filepath)
        self.recent_models = self.recent_models[:self.ui.recent_files_limit]


# 全局配置实例
_settings: Optional[Settings] = None


def get_settings() -> Settings:
    """获取全局配置"""
    global _settings
    if _settings is None:
        _settings = Settings.load()
    return _settings


def save_settings():
    """保存全局配置"""
    global _settings
    if _settings is not None:
        _settings.save()
