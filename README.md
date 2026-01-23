# HighLight - 高光谱图像分析软件

基于 PyQt5 和 PyTorch 的高光谱图像数据分析软件，支持多种数据格式加载、深度学习模型推理和分类结果可视化。

## 功能特性

- **多格式数据支持**: ENVI (.hdr/.dat/.img)、HDF5 (.h5/.hdf5)、GeoTIFF (.tif/.tiff)、MATLAB (.mat)
- **深度学习分类**: 基于 PyTorch 的像素级分类模型
- **预处理功能**: 滤波、归一化、波段选择
- **多种分析方法**: 分类、异常检测、降维（PCA/MNF/ICA）
- **交互式可视化**: RGB波段合成、光谱曲线查看、分类结果伪彩色显示
- **结果导出**: 支持 PNG、TIFF、Numpy 格式导出

## 项目架构

```
HighLight/
├── highlight_app.py              # 主入口（推荐）
├── main.py                       # 兼容入口
├── requirements.txt              # 依赖列表
├── README.md
│
├── config/                       # 配置模块
│   ├── __init__.py
│   └── settings.py               # 全局配置管理
│
├── ui/                           # 用户界面
│   ├── __init__.py
│   ├── main_window.py            # 主窗口
│   └── widgets/                  # UI组件
│       ├── __init__.py
│       ├── image_viewer.py       # 图像查看器
│       └── spectrum_plot.py      # 光谱曲线组件
│
├── preprocessing/                # 预处理模块
│   ├── __init__.py
│   ├── filters.py                # 空间/光谱滤波
│   ├── normalization.py          # 归一化处理
│   └── band_selection.py         # 波段选择
│
├── analysis/                     # 分析模块
│   ├── __init__.py
│   ├── base_analyzer.py          # 分析器基类
│   ├── classification.py         # 分类分析
│   ├── anomaly_detection.py      # 异常检测
│   └── dimension_reduction.py    # 降维分析
│
├── models/                       # 深度学习模型
│   ├── __init__.py
│   ├── base_model.py             # 模型基类
│   └── classifier.py             # 分类模型
│
├── infrastructure/               # 基础设施
│   ├── __init__.py
│   ├── data_io/                  # 数据输入输出
│   │   ├── __init__.py
│   │   ├── loader.py             # 数据加载器
│   │   └── exporter.py           # 数据导出器
│   ├── logging/                  # 日志模块
│   │   ├── __init__.py
│   │   └── logger.py
│   └── domain/                   # 领域模型
│       ├── __init__.py
│       ├── hyperspectral_data.py # 高光谱数据模型
│       └── analysis_result.py    # 分析结果模型
│
├── utils/                        # 工具模块
│   ├── __init__.py
│   └── colormap.py               # 配色方案
│
└── core/                         # 核心模块（旧版兼容）
    ├── __init__.py
    ├── data_loader.py
    ├── model_inference.py
    └── result_processor.py
```

## 架构设计

```
主入口 (highlight_app.py)
    ↓
主窗口 (ui/main_window.py)
    ↓
    ├── 预处理模块 (preprocessing/)
    │   ├── filters.py (空间/光谱滤波)
    │   ├── normalization.py (归一化)
    │   └── band_selection.py (波段选择)
    │
    ├── 分析模块 (analysis/)
    │   ├── classification.py → 深度学习分类
    │   ├── anomaly_detection.py → RX/马氏距离异常检测
    │   └── dimension_reduction.py → PCA/MNF/ICA降维
    │
    └── 基础设施 (infrastructure/)
        ├── data_io/ (数据加载/导出)
        ├── logging/ (日志系统)
        └── domain/ (领域模型)
```

## 安装

### 1. 创建虚拟环境（推荐）

```bash
python -m venv venv
# Windows
venv\Scripts\activate
# Linux/Mac
source venv/bin/activate
```

### 2. 安装依赖

```bash
pip install -r requirements.txt
```

### 3. 创建示例模型（可选）

```bash
python create_example_model.py
```

## 运行

```bash
# 推荐方式
python highlight_app.py

# 或使用兼容入口
python main.py
```

## 使用说明

### 1. 加载高光谱数据

点击 **文件 → 打开高光谱数据** 或工具栏的 **打开数据** 按钮。

### 2. 数据预处理（可选）

- **滤波**: 空间滤波（均值、中值、高斯）或光谱滤波（SG、移动平均）
- **归一化**: Min-Max、Z-Score、SNV、MSC等方法
- **波段选择**: 基于方差、相关性的自动波段选择

### 3. 加载预训练模型

点击 **文件 → 加载模型** 选择 PyTorch 模型权重文件 (.pth/.pt)。

模型权重文件格式：
```python
{
    'model_state_dict': model.state_dict(),
    'in_channels': 200,      # 输入波段数
    'num_classes': 16,       # 类别数
    'model_type': 'SpectralClassifier'
}
```

### 4. 运行分析

- **分类分析**: 基于深度学习的像素级分类
- **异常检测**: RX、马氏距离、局部RX等方法
- **降维分析**: PCA、MNF、ICA

### 5. 查看和导出结果

- 左侧显示原始高光谱图像
- 右侧显示分析结果
- 点击图像查看光谱曲线
- 导出结果为 PNG/TIFF/NPY 格式

## 支持的数据格式

| 格式 | 扩展名 | 依赖库 |
|------|--------|--------|
| ENVI | .hdr, .dat, .img | spectral |
| HDF5 | .h5, .hdf5 | h5py |
| GeoTIFF | .tif, .tiff | rasterio |
| MATLAB | .mat | scipy |

## 分析方法

### 分类分析
- 1D CNN 光谱分类器
- MLP 多层感知机分类器
- 支持自定义PyTorch模型

### 异常检测
- RX (Reed-Xiaoli) 检测器
- 马氏距离检测器
- 局部RX检测器
- 基于PCA的检测器

### 降维分析
- PCA (主成分分析)
- MNF (最小噪声分离)
- ICA (独立成分分析)

## 自定义模型

继承 `models.base_model.BaseModel` 类：

```python
from models.base_model import BaseModel
import torch.nn as nn

class MyClassifier(BaseModel):
    def __init__(self, in_channels, num_classes):
        super().__init__(in_channels, num_classes)
        self.network = nn.Sequential(...)
        
    def forward(self, x):
        return self.network(x)
```

## 快捷键

| 快捷键 | 功能 |
|--------|------|
| Ctrl+O | 打开数据 |
| Ctrl+M | 加载模型 |
| F5 | 运行分析 |
| Ctrl+E | 导出结果 |

## 系统要求

- Python 3.8+
- PyQt5 5.15+
- PyTorch 1.10+
- 推荐使用 GPU 加速推理

## 日志

日志文件保存在:
- Windows: `%APPDATA%\HighLight\logs\`
- Linux/Mac: `~/.HighLight/logs/`

## 配置

配置文件保存在:
- Windows: `%APPDATA%\HighLight\config.json`
- Linux/Mac: `~/.HighLight/config.json`

## Windows 打包

### 构建可执行文件

1. 安装构建依赖:
```bash
pip install -r requirements-build.txt
```

2. 运行构建脚本:
```bash
# 使用批处理脚本
build.bat

# 或使用Python脚本
python build_windows.py

# 生成单文件EXE（体积大，启动慢）
python build_windows.py --onefile

# 调试模式（显示控制台）
python build_windows.py --debug

# 清理构建目录
python build_windows.py --clean
```

3. 输出目录: `dist/HighLight/`

### 创建安装包

1. 下载并安装 [Inno Setup](https://jrsoftware.org/isdl.php)

2. 打开 `installer/setup.iss`

3. 编译生成安装包: `dist/HighLight_Setup_x.x.x.exe`

### 打包注意事项

- **体积**: GPU版PyTorch约2GB，可使用CPU版本减小体积
- **启动速度**: 文件夹模式比单文件模式启动更快
- **杀毒软件**: 未签名的EXE可能被误报，建议进行代码签名

## 许可证

MIT License
