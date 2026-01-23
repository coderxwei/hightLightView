"""
光谱曲线绘制组件
"""
import numpy as np
from PyQt5.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QCheckBox
from PyQt5.QtCore import Qt

import matplotlib
matplotlib.use('Qt5Agg')

# 配置中文字体支持
import matplotlib.pyplot as plt
plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'WenQuanYi Micro Hei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False  # 解决负号显示问题

from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.backends.backend_qt5agg import NavigationToolbar2QT as NavigationToolbar
from matplotlib.figure import Figure


class SpectrumPlot(QWidget):
    """光谱曲线显示组件"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        
        self.wavelengths = None
        self.spectra = []  # 存储多条光谱
        self.spectrum_labels = []
        self.colors = ['#1f77b4', '#ff7f0e', '#2ca02c', '#d62728', '#9467bd',
                      '#8c564b', '#e377c2', '#7f7f7f', '#bcbd22', '#17becf']
        
        self._init_ui()
        
    def _init_ui(self):
        """初始化UI"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        
        # 卡片容器
        card = QWidget()
        card.setStyleSheet("""
            QWidget {
                background-color: #ffffff;
                border-radius: 12px;
            }
        """)
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(16, 16, 16, 16)
        card_layout.setSpacing(12)
        
        # 标题栏
        header = QWidget()
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(0, 0, 0, 0)
        
        title_label = QLabel("📈 光谱曲线")
        title_label.setStyleSheet("""
            font-weight: 600; 
            font-size: 15px; 
            color: #1e293b;
        """)
        header_layout.addWidget(title_label)
        header_layout.addStretch()
        
        # 控制按钮
        self.grid_check = QCheckBox("网格")
        self.grid_check.setChecked(True)
        self.grid_check.setStyleSheet("""
            QCheckBox {
                color: #64748b;
                font-size: 12px;
            }
        """)
        self.grid_check.stateChanged.connect(self._update_plot)
        header_layout.addWidget(self.grid_check)
        
        self.clear_btn = QPushButton("清除")
        self.clear_btn.setFixedSize(60, 28)
        self.clear_btn.setStyleSheet("""
            QPushButton {
                background-color: #fef2f2;
                color: #ef4444;
                border: 1px solid #fecaca;
                border-radius: 6px;
                font-size: 12px;
                font-weight: 500;
            }
            QPushButton:hover {
                background-color: #fee2e2;
                border-color: #fca5a5;
            }
        """)
        self.clear_btn.clicked.connect(self.clear_spectra)
        header_layout.addWidget(self.clear_btn)
        
        card_layout.addWidget(header)
        
        # Matplotlib 图形
        self.figure = Figure(figsize=(6, 3), dpi=100, facecolor='#ffffff')
        self.canvas = FigureCanvas(self.figure)
        self.ax = self.figure.add_subplot(111)
        
        # 工具栏
        self.toolbar = NavigationToolbar(self.canvas, self)
        self.toolbar.setStyleSheet("""
            QToolBar {
                background-color: #f8fafc;
                border: 1px solid #e2e8f0;
                border-radius: 6px;
                padding: 2px;
            }
        """)
        card_layout.addWidget(self.toolbar)
        card_layout.addWidget(self.canvas)
        
        # 信息标签
        self.info_label = QLabel("💡 点击图像查看像素光谱")
        self.info_label.setStyleSheet("""
            color: #64748b; 
            font-size: 12px;
            padding: 8px;
            background-color: #f8fafc;
            border-radius: 6px;
        """)
        card_layout.addWidget(self.info_label)
        
        layout.addWidget(card)
        
        self._setup_plot()
        
    def _setup_plot(self):
        """设置图表"""
        self.ax.set_xlabel('波段/波长')
        self.ax.set_ylabel('反射率/DN值')
        self.ax.set_title('光谱曲线')
        self.ax.grid(True, alpha=0.3)
        self.figure.tight_layout()
        self.canvas.draw()
        
    def set_wavelengths(self, wavelengths: np.ndarray):
        """设置波长数组"""
        self.wavelengths = wavelengths
        
    def add_spectrum(self, spectrum: np.ndarray, label: str = None, color: str = None):
        """
        添加一条光谱曲线
        
        Args:
            spectrum: 光谱数据
            label: 标签
            color: 颜色
        """
        if label is None:
            label = f"光谱 {len(self.spectra) + 1}"
            
        if color is None:
            color = self.colors[len(self.spectra) % len(self.colors)]
            
        self.spectra.append(spectrum)
        self.spectrum_labels.append(label)
        
        self._update_plot()
        
    def set_spectrum(self, spectrum: np.ndarray, row: int = None, col: int = None):
        """
        设置单条光谱（清除之前的）
        
        Args:
            spectrum: 光谱数据
            row: 行坐标
            col: 列坐标
        """
        self.spectra = [spectrum]
        
        if row is not None and col is not None:
            self.spectrum_labels = [f"像素 ({row}, {col})"]
        else:
            self.spectrum_labels = ["光谱"]
            
        self._update_plot()
        
    def clear_spectra(self):
        """清除所有光谱"""
        self.spectra = []
        self.spectrum_labels = []
        self._update_plot()
        
    def _update_plot(self):
        """更新图表"""
        self.ax.clear()
        
        if not self.spectra:
            self.ax.set_xlabel('波段/波长')
            self.ax.set_ylabel('反射率/DN值')
            self.ax.set_title('光谱曲线')
            self.ax.text(0.5, 0.5, '点击图像查看像素光谱', 
                        ha='center', va='center', transform=self.ax.transAxes,
                        fontsize=12, color='gray')
        else:
            x = self.wavelengths if self.wavelengths is not None else np.arange(len(self.spectra[0]))
            
            for i, (spectrum, label) in enumerate(zip(self.spectra, self.spectrum_labels)):
                color = self.colors[i % len(self.colors)]
                self.ax.plot(x, spectrum, label=label, color=color, linewidth=1.5)
                
            self.ax.set_xlabel('波长 (nm)' if self.wavelengths is not None else '波段索引')
            self.ax.set_ylabel('反射率/DN值')
            self.ax.set_title('光谱曲线')
            
            if len(self.spectra) > 1:
                self.ax.legend(loc='upper right', fontsize=8)
                
            # 更新信息标签
            if len(self.spectra) == 1:
                spectrum = self.spectra[0]
                self.info_label.setText(
                    f"最小值: {spectrum.min():.4f}, 最大值: {spectrum.max():.4f}, "
                    f"均值: {spectrum.mean():.4f}"
                )
            else:
                self.info_label.setText(f"显示 {len(self.spectra)} 条光谱曲线")
                
        if self.grid_check.isChecked():
            self.ax.grid(True, alpha=0.3)
            
        self.figure.tight_layout()
        self.canvas.draw()
        
    def save_figure(self, filepath: str):
        """保存图表"""
        self.figure.savefig(filepath, dpi=150, bbox_inches='tight')


class ResultLegend(QWidget):
    """分类结果图例组件"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        
        self.legend_info = []
        self._init_ui()
        
    def _init_ui(self):
        """初始化UI"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)
        
        # 标题
        title_label = QLabel("分类图例")
        title_label.setStyleSheet("font-weight: bold; font-size: 14px;")
        layout.addWidget(title_label)
        
        # Matplotlib 图形
        self.figure = Figure(figsize=(3, 4), dpi=100)
        self.canvas = FigureCanvas(self.figure)
        self.ax = self.figure.add_subplot(111)
        
        layout.addWidget(self.canvas)
        
        # 统计信息
        self.stats_label = QLabel("")
        self.stats_label.setWordWrap(True)
        layout.addWidget(self.stats_label)
        
        self._setup_plot()
        
    def _setup_plot(self):
        """设置图表"""
        self.ax.axis('off')
        self.figure.tight_layout()
        self.canvas.draw()
        
    def set_legend(self, legend_info: list):
        """
        设置图例信息
        
        Args:
            legend_info: 图例信息列表，每项包含 class_idx, name, color, count, percentage
        """
        self.legend_info = legend_info
        self._update_legend()
        
    def _update_legend(self):
        """更新图例显示"""
        self.ax.clear()
        self.ax.axis('off')
        
        if not self.legend_info:
            self.canvas.draw()
            return
            
        n_items = len(self.legend_info)
        
        for i, item in enumerate(self.legend_info):
            y = 1 - (i + 0.5) / n_items
            
            # 颜色块
            color = np.array(item['color']) / 255.0
            self.ax.add_patch(plt.Rectangle(
                (0.05, y - 0.03), 0.1, 0.06,
                facecolor=color, edgecolor='black', linewidth=0.5
            ))
            
            # 文字
            text = f"{item['name']}: {item['percentage']:.1f}%"
            self.ax.text(0.2, y, text, va='center', fontsize=9)
            
        self.ax.set_xlim(0, 1)
        self.ax.set_ylim(0, 1)
        
        self.figure.tight_layout()
        self.canvas.draw()
        
        # 更新统计信息
        total = sum(item['count'] for item in self.legend_info)
        self.stats_label.setText(f"总像素数: {total:,}")


# matplotlib.pyplot 已在文件顶部导入
