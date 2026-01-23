"""
高光谱图像查看器组件
支持缩放、平移、像素点击
"""
import numpy as np
from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                            QScrollArea, QSlider, QSpinBox, QGroupBox,
                            QComboBox, QPushButton)
from PyQt5.QtCore import Qt, pyqtSignal, QPoint
from PyQt5.QtGui import QImage, QPixmap, QPainter, QPen, QColor


class ImageLabel(QLabel):
    """可交互的图像标签"""
    
    pixel_clicked = pyqtSignal(int, int)  # row, col
    mouse_moved = pyqtSignal(int, int)    # row, col
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMouseTracking(True)
        self.scale_factor = 1.0
        self.original_pixmap = None
        self.crosshair_pos = None
        
    def set_image(self, image: np.ndarray):
        """设置图像"""
        if image.dtype != np.uint8:
            image = (image * 255).astype(np.uint8)
            
        h, w, c = image.shape
        bytes_per_line = c * w
        
        if c == 3:
            qimage = QImage(image.data, w, h, bytes_per_line, QImage.Format_RGB888)
        elif c == 4:
            qimage = QImage(image.data, w, h, bytes_per_line, QImage.Format_RGBA8888)
        else:
            # 灰度图
            qimage = QImage(image.data, w, h, w, QImage.Format_Grayscale8)
            
        self.original_pixmap = QPixmap.fromImage(qimage)
        self._update_display()
        
    def _update_display(self):
        """更新显示"""
        if self.original_pixmap is None:
            return
            
        scaled_pixmap = self.original_pixmap.scaled(
            int(self.original_pixmap.width() * self.scale_factor),
            int(self.original_pixmap.height() * self.scale_factor),
            Qt.KeepAspectRatio,
            Qt.SmoothTransformation
        )
        
        # 绘制十字线
        if self.crosshair_pos:
            painter = QPainter(scaled_pixmap)
            pen = QPen(QColor(255, 255, 0), 2)
            painter.setPen(pen)
            
            x = int(self.crosshair_pos[1] * self.scale_factor)
            y = int(self.crosshair_pos[0] * self.scale_factor)
            
            painter.drawLine(x - 10, y, x + 10, y)
            painter.drawLine(x, y - 10, x, y + 10)
            painter.end()
            
        self.setPixmap(scaled_pixmap)
        
    def set_scale(self, scale: float):
        """设置缩放比例"""
        self.scale_factor = scale
        self._update_display()
        
    def set_crosshair(self, row: int, col: int):
        """设置十字线位置"""
        self.crosshair_pos = (row, col)
        self._update_display()
        
    def mousePressEvent(self, event):
        """鼠标点击事件"""
        if event.button() == Qt.LeftButton and self.original_pixmap:
            x = int(event.pos().x() / self.scale_factor)
            y = int(event.pos().y() / self.scale_factor)
            
            # 确保在图像范围内
            if (0 <= x < self.original_pixmap.width() and 
                0 <= y < self.original_pixmap.height()):
                self.pixel_clicked.emit(y, x)  # row, col
                
    def mouseMoveEvent(self, event):
        """鼠标移动事件"""
        if self.original_pixmap:
            x = int(event.pos().x() / self.scale_factor)
            y = int(event.pos().y() / self.scale_factor)
            
            if (0 <= x < self.original_pixmap.width() and 
                0 <= y < self.original_pixmap.height()):
                self.mouse_moved.emit(y, x)


class ImageViewer(QWidget):
    """图像查看器"""
    
    pixel_clicked = pyqtSignal(int, int)
    pixel_hovered = pyqtSignal(int, int)
    
    def __init__(self, title: str = "图像", parent=None):
        super().__init__(parent)
        self.title = title
        self.image_data = None
        self.current_display = None
        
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
        
        title_label = QLabel(self.title)
        title_label.setStyleSheet("""
            font-weight: 600; 
            font-size: 15px; 
            color: #1e293b;
        """)
        header_layout.addWidget(title_label)
        header_layout.addStretch()
        
        # 缩放控制
        self.zoom_slider = QSlider(Qt.Horizontal)
        self.zoom_slider.setRange(10, 500)
        self.zoom_slider.setValue(100)
        self.zoom_slider.setFixedWidth(100)
        self.zoom_slider.valueChanged.connect(self._on_zoom_changed)
        header_layout.addWidget(self.zoom_slider)
        
        self.zoom_label = QLabel("100%")
        self.zoom_label.setStyleSheet("color: #64748b; font-size: 12px; min-width: 40px;")
        header_layout.addWidget(self.zoom_label)
        
        # 适应窗口按钮
        self.fit_btn = QPushButton("适应")
        self.fit_btn.setFixedSize(60, 28)
        self.fit_btn.setStyleSheet("""
            QPushButton {
                background-color: #f1f5f9;
                color: #475569;
                border: 1px solid #e2e8f0;
                border-radius: 6px;
                font-size: 12px;
                font-weight: 500;
            }
            QPushButton:hover {
                background-color: #e2e8f0;
                border-color: #cbd5e1;
            }
        """)
        self.fit_btn.clicked.connect(self._fit_to_window)
        header_layout.addWidget(self.fit_btn)
        
        card_layout.addWidget(header)
        
        # 滚动区域
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setAlignment(Qt.AlignCenter)
        self.scroll_area.setStyleSheet("""
            QScrollArea {
                border: 1px solid #e2e8f0;
                border-radius: 8px;
                background-color: #f8fafc;
            }
        """)
        
        # 图像标签
        self.image_label = ImageLabel()
        self.image_label.pixel_clicked.connect(self._on_pixel_clicked)
        self.image_label.mouse_moved.connect(self._on_pixel_hovered)
        
        self.scroll_area.setWidget(self.image_label)
        card_layout.addWidget(self.scroll_area)
        
        # 坐标显示
        self.coord_label = QLabel("坐标: -")
        self.coord_label.setStyleSheet("""
            color: #64748b; 
            font-size: 12px;
            padding: 4px 0;
        """)
        card_layout.addWidget(self.coord_label)
        
        layout.addWidget(card)
        
    def set_image(self, image: np.ndarray):
        """设置图像数据"""
        self.image_data = image
        self.current_display = image.copy()
        self.image_label.set_image(image)
        
    def _on_zoom_changed(self, value):
        """缩放变化"""
        scale = value / 100.0
        self.image_label.set_scale(scale)
        self.zoom_label.setText(f"{value}%")
        
    def _fit_to_window(self):
        """适应窗口大小"""
        if self.image_label.original_pixmap is None:
            return
            
        viewport_size = self.scroll_area.viewport().size()
        img_size = self.image_label.original_pixmap.size()
        
        scale_w = viewport_size.width() / img_size.width()
        scale_h = viewport_size.height() / img_size.height()
        scale = min(scale_w, scale_h) * 100
        
        self.zoom_slider.setValue(int(scale))
        
    def _on_pixel_clicked(self, row, col):
        """像素点击"""
        self.image_label.set_crosshair(row, col)
        self.pixel_clicked.emit(row, col)
        
    def _on_pixel_hovered(self, row, col):
        """像素悬停"""
        self.coord_label.setText(f"坐标: ({row}, {col})")
        self.pixel_hovered.emit(row, col)
        
    def set_crosshair(self, row: int, col: int):
        """设置十字线位置"""
        self.image_label.set_crosshair(row, col)


class BandSelectorViewer(ImageViewer):
    """带波段选择的图像查看器"""
    
    def __init__(self, title: str = "高光谱图像", parent=None):
        self.hyperspectral_data = None
        self.r_band = 0
        self.g_band = 0
        self.b_band = 0
        
        super().__init__(title, parent)
        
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
        
        # 标题
        title_label = QLabel(self.title)
        title_label.setStyleSheet("""
            font-weight: 600; 
            font-size: 15px; 
            color: #1e293b;
        """)
        card_layout.addWidget(title_label)
        
        # 波段选择面板
        band_panel = QWidget()
        band_panel.setStyleSheet("""
            QWidget {
                background-color: #f8fafc;
                border-radius: 8px;
            }
        """)
        band_layout = QHBoxLayout(band_panel)
        band_layout.setContentsMargins(12, 10, 12, 10)
        band_layout.setSpacing(12)
        
        # R波段
        r_label = QLabel("R")
        r_label.setStyleSheet("color: #ef4444; font-weight: 600; font-size: 13px;")
        band_layout.addWidget(r_label)
        self.r_spin = QSpinBox()
        self.r_spin.setRange(0, 0)
        self.r_spin.setFixedWidth(70)
        self.r_spin.valueChanged.connect(self._on_band_changed)
        band_layout.addWidget(self.r_spin)
        
        # G波段
        g_label = QLabel("G")
        g_label.setStyleSheet("color: #22c55e; font-weight: 600; font-size: 13px;")
        band_layout.addWidget(g_label)
        self.g_spin = QSpinBox()
        self.g_spin.setRange(0, 0)
        self.g_spin.setFixedWidth(70)
        self.g_spin.valueChanged.connect(self._on_band_changed)
        band_layout.addWidget(self.g_spin)
        
        # B波段
        b_label = QLabel("B")
        b_label.setStyleSheet("color: #3b82f6; font-weight: 600; font-size: 13px;")
        band_layout.addWidget(b_label)
        self.b_spin = QSpinBox()
        self.b_spin.setRange(0, 0)
        self.b_spin.setFixedWidth(70)
        self.b_spin.valueChanged.connect(self._on_band_changed)
        band_layout.addWidget(self.b_spin)
        
        band_layout.addSpacing(16)
        
        # 预设
        preset_label = QLabel("预设")
        preset_label.setStyleSheet("color: #64748b; font-size: 12px;")
        band_layout.addWidget(preset_label)
        self.preset_combo = QComboBox()
        self.preset_combo.addItems(["自定义", "真彩色", "假彩色", "植被指数"])
        self.preset_combo.setFixedWidth(100)
        self.preset_combo.currentTextChanged.connect(self._on_preset_changed)
        band_layout.addWidget(self.preset_combo)
        
        band_layout.addStretch()
        card_layout.addWidget(band_panel)
        
        # 缩放控制栏
        control_widget = QWidget()
        control_layout = QHBoxLayout(control_widget)
        control_layout.setContentsMargins(0, 0, 0, 0)
        
        zoom_icon = QLabel("🔍")
        zoom_icon.setStyleSheet("font-size: 14px;")
        control_layout.addWidget(zoom_icon)
        
        self.zoom_slider = QSlider(Qt.Horizontal)
        self.zoom_slider.setRange(10, 500)
        self.zoom_slider.setValue(100)
        self.zoom_slider.setFixedWidth(120)
        self.zoom_slider.valueChanged.connect(self._on_zoom_changed)
        control_layout.addWidget(self.zoom_slider)
        
        self.zoom_label = QLabel("100%")
        self.zoom_label.setStyleSheet("color: #64748b; font-size: 12px; min-width: 40px;")
        control_layout.addWidget(self.zoom_label)
        
        self.fit_btn = QPushButton("适应窗口")
        self.fit_btn.setFixedSize(72, 28)
        self.fit_btn.setStyleSheet("""
            QPushButton {
                background-color: #f1f5f9;
                color: #475569;
                border: 1px solid #e2e8f0;
                border-radius: 6px;
                font-size: 12px;
                font-weight: 500;
            }
            QPushButton:hover {
                background-color: #e2e8f0;
                border-color: #cbd5e1;
            }
        """)
        self.fit_btn.clicked.connect(self._fit_to_window)
        control_layout.addWidget(self.fit_btn)
        
        control_layout.addStretch()
        card_layout.addWidget(control_widget)
        
        # 滚动区域
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setAlignment(Qt.AlignCenter)
        self.scroll_area.setStyleSheet("""
            QScrollArea {
                border: 1px solid #e2e8f0;
                border-radius: 8px;
                background-color: #f8fafc;
            }
        """)
        
        self.image_label = ImageLabel()
        self.image_label.pixel_clicked.connect(self._on_pixel_clicked)
        self.image_label.mouse_moved.connect(self._on_pixel_hovered)
        
        self.scroll_area.setWidget(self.image_label)
        card_layout.addWidget(self.scroll_area)
        
        # 坐标显示
        self.coord_label = QLabel("📍 坐标: -")
        self.coord_label.setStyleSheet("""
            color: #64748b; 
            font-size: 12px;
            padding: 4px 0;
        """)
        card_layout.addWidget(self.coord_label)
        
        layout.addWidget(card)
        
    def set_hyperspectral_data(self, data: np.ndarray):
        """设置高光谱数据"""
        self.hyperspectral_data = data
        n_bands = data.shape[2]
        
        # 更新波段选择范围
        self.r_spin.setRange(0, n_bands - 1)
        self.g_spin.setRange(0, n_bands - 1)
        self.b_spin.setRange(0, n_bands - 1)
        
        # 设置默认波段
        self.r_spin.setValue(min(int(n_bands * 0.7), n_bands - 1))
        self.g_spin.setValue(int(n_bands * 0.5))
        self.b_spin.setValue(int(n_bands * 0.3))
        
        self._update_rgb_display()
        
    def _on_band_changed(self):
        """波段选择变化"""
        self.r_band = self.r_spin.value()
        self.g_band = self.g_spin.value()
        self.b_band = self.b_spin.value()
        self._update_rgb_display()
        
    def _on_preset_changed(self, preset: str):
        """预设变化"""
        if self.hyperspectral_data is None:
            return
            
        n_bands = self.hyperspectral_data.shape[2]
        
        if preset == "真彩色":
            # 假设波段对应可见光
            self.r_spin.setValue(min(int(n_bands * 0.7), n_bands - 1))
            self.g_spin.setValue(int(n_bands * 0.5))
            self.b_spin.setValue(int(n_bands * 0.3))
        elif preset == "假彩色":
            # NIR-R-G
            self.r_spin.setValue(min(int(n_bands * 0.85), n_bands - 1))
            self.g_spin.setValue(min(int(n_bands * 0.7), n_bands - 1))
            self.b_spin.setValue(int(n_bands * 0.5))
        elif preset == "植被指数":
            # 使用近红外和红波段
            self.r_spin.setValue(min(int(n_bands * 0.85), n_bands - 1))
            self.g_spin.setValue(min(int(n_bands * 0.65), n_bands - 1))
            self.b_spin.setValue(int(n_bands * 0.3))
            
    def _update_rgb_display(self):
        """更新RGB显示"""
        if self.hyperspectral_data is None:
            return
            
        rgb = np.stack([
            self.hyperspectral_data[:, :, self.r_band],
            self.hyperspectral_data[:, :, self.g_band],
            self.hyperspectral_data[:, :, self.b_band]
        ], axis=-1)
        
        # 归一化
        rgb = self._normalize_image(rgb)
        self.set_image(rgb.astype(np.uint8))
        
    def _normalize_image(self, img: np.ndarray) -> np.ndarray:
        """归一化图像到0-255"""
        img = img.astype(np.float32)
        
        for i in range(img.shape[2]):
            band = img[:, :, i]
            valid = band[~np.isnan(band)]
            if len(valid) > 0:
                p2, p98 = np.percentile(valid, (2, 98))
                band = np.clip(band, p2, p98)
                if p98 > p2:
                    band = (band - p2) / (p98 - p2) * 255
                else:
                    band = np.zeros_like(band)
                img[:, :, i] = band
                
        return img
