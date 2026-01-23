"""
主窗口实现
"""
import os
import sys
import numpy as np
from PyQt5.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
                            QSplitter, QMenuBar, QMenu, QAction, QToolBar,
                            QStatusBar, QFileDialog, QMessageBox, QProgressBar,
                            QLabel, QGroupBox, QTextEdit, QPushButton, QDockWidget,
                            QApplication, QTabWidget)
from PyQt5.QtCore import Qt, QThread, pyqtSignal
from PyQt5.QtGui import QIcon, QKeySequence

from ui.widgets.image_viewer import ImageViewer, BandSelectorViewer
from ui.widgets.spectrum_plot import SpectrumPlot, ResultLegend

# 使用新的模块化架构
try:
    from infrastructure.data_io import HyperspectralDataLoader
    from infrastructure.domain import HyperspectralData, ClassificationResult
    from analysis.classification import ClassificationAnalyzer
    from utils.colormap import ClassificationColormap
    USE_NEW_ARCH = True
except ImportError:
    # 回退到旧模块
    from core.data_loader import HyperspectralDataLoader
    from core.model_inference import ModelInference
    from core.result_processor import ResultProcessor
    USE_NEW_ARCH = False


class InferenceThread(QThread):
    """推理线程"""
    
    progress = pyqtSignal(int, int)  # current, total
    finished = pyqtSignal(np.ndarray)  # result
    error = pyqtSignal(str)
    
    def __init__(self, inference_engine: ModelInference, data: np.ndarray):
        super().__init__()
        self.inference_engine = inference_engine
        self.data = data
        
    def run(self):
        try:
            result = self.inference_engine.predict(
                self.data,
                progress_callback=lambda cur, total: self.progress.emit(cur, total)
            )
            self.finished.emit(result)
        except Exception as e:
            self.error.emit(str(e))


class MainWindow(QMainWindow):
    """高光谱分析软件主窗口"""
    
    def __init__(self):
        super().__init__()
        
        # 数据和模型
        self.data_loader = HyperspectralDataLoader()
        self.inference_engine = ModelInference()
        self.result_processor = ResultProcessor()
        
        # 状态
        self.hyperspectral_data = None
        self.classification_result = None
        self.current_file = None
        self.current_model = None
        
        self._init_ui()
        self._create_menus()
        self._create_toolbar()
        self._create_statusbar()
        self._connect_signals()
        
    def _init_ui(self):
        """初始化UI"""
        self.setWindowTitle("HighLight - 高光谱图像分析软件")
        self.setGeometry(100, 100, 1500, 950)
        
        # 中央组件
        central_widget = QWidget()
        central_widget.setStyleSheet("background-color: #f5f7fa;")
        self.setCentralWidget(central_widget)
        
        # 主布局
        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(16, 16, 16, 16)
        main_layout.setSpacing(16)
        
        # 创建分割器
        main_splitter = QSplitter(Qt.Horizontal)
        main_splitter.setStyleSheet("""
            QSplitter::handle {
                background-color: transparent;
                width: 8px;
            }
            QSplitter::handle:hover {
                background-color: #e2e8f0;
                border-radius: 4px;
            }
        """)
        
        # 左侧面板 - 原始图像和光谱
        left_widget = QWidget()
        left_widget.setStyleSheet("background-color: transparent;")
        left_layout = QVBoxLayout(left_widget)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(16)
        
        # 原始图像查看器
        self.original_viewer = BandSelectorViewer("📊 原始高光谱图像")
        left_layout.addWidget(self.original_viewer, 3)
        
        # 光谱曲线
        self.spectrum_plot = SpectrumPlot()
        left_layout.addWidget(self.spectrum_plot, 2)
        
        # 右侧面板 - 分类结果和图例
        right_widget = QWidget()
        right_widget.setStyleSheet("background-color: transparent;")
        right_layout = QVBoxLayout(right_widget)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(16)
        
        # 分类结果查看器
        self.result_viewer = ImageViewer("🎯 分类结果")
        right_layout.addWidget(self.result_viewer, 3)
        
        # 图例和统计面板
        bottom_panel = QWidget()
        bottom_panel.setStyleSheet("""
            QWidget {
                background-color: #ffffff;
                border-radius: 12px;
            }
        """)
        bottom_layout = QHBoxLayout(bottom_panel)
        bottom_layout.setContentsMargins(16, 16, 16, 16)
        bottom_layout.setSpacing(16)
        
        # 图例
        self.legend_widget = self._create_legend_widget()
        bottom_layout.addWidget(self.legend_widget, 1)
        
        # 统计信息
        self.stats_widget = self._create_stats_widget()
        bottom_layout.addWidget(self.stats_widget, 1)
        
        right_layout.addWidget(bottom_panel, 2)
        
        # 添加到分割器
        main_splitter.addWidget(left_widget)
        main_splitter.addWidget(right_widget)
        main_splitter.setSizes([750, 750])
        
        main_layout.addWidget(main_splitter)
        
    def _create_legend_widget(self) -> QWidget:
        """创建图例组件"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)
        
        # 标题
        title = QLabel("🏷️ 分类图例")
        title.setStyleSheet("""
            font-weight: 600;
            font-size: 14px;
            color: #1e293b;
            padding-bottom: 4px;
        """)
        layout.addWidget(title)
        
        self.legend_text = QTextEdit()
        self.legend_text.setReadOnly(True)
        self.legend_text.setStyleSheet("""
            QTextEdit {
                border: 1px solid #e2e8f0;
                border-radius: 8px;
                background-color: #f8fafc;
                padding: 8px;
                font-size: 12px;
            }
        """)
        layout.addWidget(self.legend_text)
        
        return widget
        
    def _create_stats_widget(self) -> QWidget:
        """创建统计信息组件"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)
        
        # 标题
        title = QLabel("📊 统计信息")
        title.setStyleSheet("""
            font-weight: 600;
            font-size: 14px;
            color: #1e293b;
            padding-bottom: 4px;
        """)
        layout.addWidget(title)
        
        self.stats_text = QTextEdit()
        self.stats_text.setReadOnly(True)
        self.stats_text.setStyleSheet("""
            QTextEdit {
                border: 1px solid #e2e8f0;
                border-radius: 8px;
                background-color: #f8fafc;
                padding: 8px;
                font-size: 12px;
            }
        """)
        layout.addWidget(self.stats_text)
        
        return widget
        
    def _create_menus(self):
        """创建菜单栏"""
        menubar = self.menuBar()
        
        # 文件菜单
        file_menu = menubar.addMenu("文件(&F)")
        
        open_action = QAction("打开高光谱数据(&O)", self)
        open_action.setShortcut(QKeySequence.Open)
        open_action.triggered.connect(self._open_data)
        file_menu.addAction(open_action)
        
        file_menu.addSeparator()
        
        load_model_action = QAction("加载模型(&M)", self)
        load_model_action.setShortcut("Ctrl+M")
        load_model_action.triggered.connect(self._load_model)
        file_menu.addAction(load_model_action)
        
        file_menu.addSeparator()
        
        export_result_action = QAction("导出结果(&E)", self)
        export_result_action.setShortcut("Ctrl+E")
        export_result_action.triggered.connect(self._export_result)
        file_menu.addAction(export_result_action)
        
        export_stats_action = QAction("导出统计信息", self)
        export_stats_action.triggered.connect(self._export_stats)
        file_menu.addAction(export_stats_action)
        
        file_menu.addSeparator()
        
        exit_action = QAction("退出(&X)", self)
        exit_action.setShortcut(QKeySequence.Quit)
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)
        
        # 分析菜单
        analysis_menu = menubar.addMenu("分析(&A)")
        
        self.run_action = QAction("运行分析(&R)", self)
        self.run_action.setShortcut("F5")
        self.run_action.triggered.connect(self._run_analysis)
        self.run_action.setEnabled(False)
        analysis_menu.addAction(self.run_action)
        
        # 视图菜单
        view_menu = menubar.addMenu("视图(&V)")
        
        fit_original_action = QAction("适应原始图像", self)
        fit_original_action.triggered.connect(lambda: self.original_viewer._fit_to_window())
        view_menu.addAction(fit_original_action)
        
        fit_result_action = QAction("适应结果图像", self)
        fit_result_action.triggered.connect(lambda: self.result_viewer._fit_to_window())
        view_menu.addAction(fit_result_action)
        
        # 帮助菜单
        help_menu = menubar.addMenu("帮助(&H)")
        
        about_action = QAction("关于(&A)", self)
        about_action.triggered.connect(self._show_about)
        help_menu.addAction(about_action)
        
    def _create_toolbar(self):
        """创建工具栏"""
        toolbar = QToolBar("主工具栏")
        toolbar.setMovable(False)
        toolbar.setIconSize(toolbar.iconSize())
        self.addToolBar(toolbar)
        
        # 工具栏按钮样式
        btn_style = """
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                                            stop:0 #667eea, stop:1 #5a67d8);
                color: white;
                border: none;
                padding: 8px 16px;
                border-radius: 8px;
                font-weight: 600;
                font-size: 13px;
                min-width: 90px;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                                            stop:0 #7c8ff5, stop:1 #667eea);
            }
            QPushButton:pressed {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                                            stop:0 #5a67d8, stop:1 #4c51bf);
            }
        """
        
        secondary_style = """
            QPushButton {
                background-color: #f1f5f9;
                color: #475569;
                border: 1px solid #e2e8f0;
                padding: 8px 16px;
                border-radius: 8px;
                font-weight: 500;
                font-size: 13px;
                min-width: 90px;
            }
            QPushButton:hover {
                background-color: #e2e8f0;
                border-color: #cbd5e1;
            }
        """
        
        run_btn_style = """
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                                            stop:0 #48bb78, stop:1 #38a169);
                color: white;
                border: none;
                padding: 8px 20px;
                border-radius: 8px;
                font-weight: 600;
                font-size: 13px;
                min-width: 100px;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                                            stop:0 #68d391, stop:1 #48bb78);
            }
            QPushButton:disabled {
                background: #d1d5db;
                color: #9ca3af;
            }
        """
        
        # 打开数据按钮
        open_btn = QPushButton("📂 打开数据")
        open_btn.setStyleSheet(btn_style)
        open_btn.clicked.connect(self._open_data)
        toolbar.addWidget(open_btn)
        
        # 加载模型按钮
        load_model_btn = QPushButton("🧠 加载模型")
        load_model_btn.setStyleSheet(btn_style)
        load_model_btn.clicked.connect(self._load_model)
        toolbar.addWidget(load_model_btn)
        
        toolbar.addSeparator()
        
        # 运行分析按钮
        self.run_btn = QPushButton("▶️ 运行分析")
        self.run_btn.setStyleSheet(run_btn_style)
        self.run_btn.clicked.connect(self._run_analysis)
        self.run_btn.setEnabled(False)
        self.run_btn.setObjectName("runBtn")
        toolbar.addWidget(self.run_btn)
        
        toolbar.addSeparator()
        
        # 导出按钮
        export_btn = QPushButton("💾 导出结果")
        export_btn.setStyleSheet(secondary_style)
        export_btn.clicked.connect(self._export_result)
        toolbar.addWidget(export_btn)
        
    def _create_statusbar(self):
        """创建状态栏"""
        self.statusbar = QStatusBar()
        self.setStatusBar(self.statusbar)
        
        # 数据信息
        self.data_info_label = QLabel("📁 未加载数据")
        self.data_info_label.setStyleSheet("""
            color: #64748b;
            font-size: 12px;
            padding: 2px 8px;
            background-color: #f1f5f9;
            border-radius: 4px;
        """)
        self.statusbar.addWidget(self.data_info_label, 1)
        
        # 模型信息
        self.model_info_label = QLabel("🧠 未加载模型")
        self.model_info_label.setStyleSheet("""
            color: #64748b;
            font-size: 12px;
            padding: 2px 8px;
            background-color: #f1f5f9;
            border-radius: 4px;
        """)
        self.statusbar.addWidget(self.model_info_label, 1)
        
        # 进度条
        self.progress_bar = QProgressBar()
        self.progress_bar.setMaximumWidth(250)
        self.progress_bar.setMinimumWidth(200)
        self.progress_bar.setVisible(False)
        self.progress_bar.setStyleSheet("""
            QProgressBar {
                border: none;
                border-radius: 6px;
                background-color: #e2e8f0;
                text-align: center;
                font-size: 11px;
                color: #475569;
                height: 14px;
            }
            QProgressBar::chunk {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                                            stop:0 #667eea, stop:1 #48bb78);
                border-radius: 6px;
            }
        """)
        self.statusbar.addPermanentWidget(self.progress_bar)
        
    def _connect_signals(self):
        """连接信号"""
        # 像素点击
        self.original_viewer.pixel_clicked.connect(self._on_pixel_clicked)
        self.result_viewer.pixel_clicked.connect(self._on_pixel_clicked)
        
    def _open_data(self):
        """打开高光谱数据"""
        filepath, _ = QFileDialog.getOpenFileName(
            self,
            "打开高光谱数据",
            "",
            "所有支持格式 (*.hdr *.dat *.img *.h5 *.hdf5 *.tif *.tiff *.mat);;"
            "ENVI (*.hdr *.dat *.img);;"
            "HDF5 (*.h5 *.hdf5);;"
            "GeoTIFF (*.tif *.tiff);;"
            "MATLAB (*.mat)"
        )
        
        if not filepath:
            return
            
        try:
            self.statusbar.showMessage("正在加载数据...")
            QApplication.processEvents()
            
            self.hyperspectral_data = self.data_loader.load(filepath)
            self.current_file = filepath
            
            # 更新显示
            self.original_viewer.set_hyperspectral_data(self.hyperspectral_data)
            
            # 设置光谱波长
            if self.data_loader.wavelengths is not None:
                self.spectrum_plot.set_wavelengths(self.data_loader.wavelengths)
                
            # 更新状态
            h, w, c = self.hyperspectral_data.shape
            self.data_info_label.setText(f"📁 {os.path.basename(filepath)} ({h}×{w}×{c})")
            self.data_info_label.setStyleSheet("""
                color: #166534;
                font-size: 12px;
                padding: 2px 8px;
                background-color: #dcfce7;
                border-radius: 4px;
                border: 1px solid #bbf7d0;
            """)
            
            # 检查是否可以运行分析
            self._update_run_button_state()
            
            self.statusbar.showMessage("数据加载完成", 3000)
            
        except Exception as e:
            QMessageBox.critical(self, "错误", f"加载数据失败:\n{str(e)}")
            self.statusbar.showMessage("数据加载失败")
            
    def _load_model(self):
        """加载模型权重"""
        filepath, _ = QFileDialog.getOpenFileName(
            self,
            "加载模型权重",
            "",
            "PyTorch模型 (*.pth *.pt);;所有文件 (*)"
        )
        
        if not filepath:
            return
            
        try:
            self.statusbar.showMessage("正在加载模型...")
            QApplication.processEvents()
            
            self.inference_engine.load_model(filepath)
            self.current_model = filepath
            
            # 更新状态
            self.model_info_label.setText(f"🧠 {os.path.basename(filepath)}")
            self.model_info_label.setStyleSheet("""
                color: #1e40af;
                font-size: 12px;
                padding: 2px 8px;
                background-color: #dbeafe;
                border-radius: 4px;
                border: 1px solid #93c5fd;
            """)
            
            # 检查是否可以运行分析
            self._update_run_button_state()
            
            self.statusbar.showMessage("模型加载完成", 3000)
            
        except Exception as e:
            QMessageBox.critical(self, "错误", f"加载模型失败:\n{str(e)}")
            self.statusbar.showMessage("模型加载失败")
            
    def _update_run_button_state(self):
        """更新运行按钮状态"""
        can_run = (self.hyperspectral_data is not None and 
                  self.inference_engine.model is not None)
        self.run_action.setEnabled(can_run)
        self.run_btn.setEnabled(can_run)
        
    def _run_analysis(self):
        """运行分析"""
        if self.hyperspectral_data is None:
            QMessageBox.warning(self, "警告", "请先加载高光谱数据")
            return
            
        if self.inference_engine.model is None:
            QMessageBox.warning(self, "警告", "请先加载模型")
            return
            
        # 检查波段数是否匹配
        data_bands = self.hyperspectral_data.shape[2]
        model_bands = self.inference_engine.config.get('in_channels', data_bands)
        
        if data_bands != model_bands:
            reply = QMessageBox.question(
                self, "波段数不匹配",
                f"数据波段数 ({data_bands}) 与模型输入通道数 ({model_bands}) 不匹配。\n"
                "是否继续？（可能导致错误结果）",
                QMessageBox.Yes | QMessageBox.No
            )
            if reply == QMessageBox.No:
                return
                
        # 开始推理
        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(0)
        self.run_btn.setEnabled(False)
        self.run_action.setEnabled(False)
        self.statusbar.showMessage("正在进行分类分析...")
        
        # 创建推理线程
        self.inference_thread = InferenceThread(
            self.inference_engine, self.hyperspectral_data
        )
        self.inference_thread.progress.connect(self._on_inference_progress)
        self.inference_thread.finished.connect(self._on_inference_finished)
        self.inference_thread.error.connect(self._on_inference_error)
        self.inference_thread.start()
        
    def _on_inference_progress(self, current, total):
        """推理进度更新"""
        progress = int(current / total * 100)
        self.progress_bar.setValue(progress)
        
    def _on_inference_finished(self, result):
        """推理完成"""
        self.classification_result = result
        
        # 设置结果处理器
        num_classes = self.inference_engine.config.get('num_classes', 16)
        self.result_processor = ResultProcessor(num_classes)
        self.result_processor.set_classification(result)
        
        # 更新结果显示
        rgb_result = self.result_processor.get_rgb_result()
        self.result_viewer.set_image(rgb_result)
        
        # 更新图例
        self._update_legend()
        
        # 更新统计信息
        self._update_stats()
        
        # 恢复UI状态
        self.progress_bar.setVisible(False)
        self.run_btn.setEnabled(True)
        self.run_action.setEnabled(True)
        self.statusbar.showMessage("分类分析完成", 5000)
        
    def _on_inference_error(self, error_msg):
        """推理错误"""
        self.progress_bar.setVisible(False)
        self.run_btn.setEnabled(True)
        self.run_action.setEnabled(True)
        
        QMessageBox.critical(self, "分析错误", f"分类分析失败:\n{error_msg}")
        self.statusbar.showMessage("分类分析失败")
        
    def _update_legend(self):
        """更新图例"""
        if self.result_processor.classification is None:
            return
            
        legend_info = self.result_processor.get_legend_info()
        
        legend_text = "<div style='font-family: Microsoft YaHei UI, sans-serif;'>"
        for item in legend_info:
            color = item['color']
            legend_text += f"""
            <div style='display: flex; align-items: center; margin: 6px 0;'>
                <span style='
                    display: inline-block;
                    width: 24px;
                    height: 16px;
                    background-color: rgb({color[0]},{color[1]},{color[2]});
                    border-radius: 4px;
                    margin-right: 8px;
                    border: 1px solid rgba(0,0,0,0.1);
                '></span>
                <span style='color: #374151; font-size: 12px;'>{item['name']}</span>
                <span style='color: #9ca3af; font-size: 11px; margin-left: auto;'>{item['percentage']:.1f}%</span>
            </div>
            """
        legend_text += "</div>"
            
        self.legend_text.setHtml(legend_text)
        
    def _update_stats(self):
        """更新统计信息"""
        if self.result_processor.classification is None:
            return
            
        stats = self.result_processor.get_statistics()
        
        stats_text = f"""
        <div style='font-family: Microsoft YaHei UI, sans-serif;'>
            <div style='
                background: linear-gradient(135deg, #667eea 0%, #5a67d8 100%);
                color: white;
                padding: 12px;
                border-radius: 8px;
                margin-bottom: 12px;
            '>
                <div style='font-size: 11px; opacity: 0.9;'>总像素数</div>
                <div style='font-size: 18px; font-weight: 600;'>{stats['total_pixels']:,}</div>
            </div>
            <div style='
                background-color: #f0fdf4;
                color: #166534;
                padding: 10px;
                border-radius: 8px;
                margin-bottom: 12px;
                border: 1px solid #bbf7d0;
            '>
                <span style='font-size: 12px;'>🏷️ 检测到 <b>{stats['num_classes']}</b> 个类别</span>
            </div>
            <div style='font-size: 11px; color: #64748b; margin-bottom: 8px;'>类别分布：</div>
        """
        
        for cs in stats['class_stats']:
            percentage = cs['percentage']
            stats_text += f"""
            <div style='margin: 4px 0;'>
                <div style='display: flex; justify-content: space-between; font-size: 12px; color: #475569;'>
                    <span>{cs['name']}</span>
                    <span style='color: #9ca3af;'>{cs['count']:,}</span>
                </div>
                <div style='
                    background-color: #e2e8f0;
                    height: 4px;
                    border-radius: 2px;
                    margin-top: 2px;
                    overflow: hidden;
                '>
                    <div style='
                        background: linear-gradient(90deg, #667eea 0%, #48bb78 100%);
                        height: 100%;
                        width: {min(percentage, 100):.1f}%;
                        border-radius: 2px;
                    '></div>
                </div>
            </div>
            """
            
        stats_text += "</div>"
        self.stats_text.setHtml(stats_text)
        
    def _on_pixel_clicked(self, row, col):
        """像素点击处理"""
        if self.hyperspectral_data is None:
            return
            
        # 获取光谱
        spectrum = self.data_loader.get_pixel_spectrum(row, col)
        self.spectrum_plot.set_spectrum(spectrum, row, col)
        
        # 同步十字线
        self.original_viewer.set_crosshair(row, col)
        if self.classification_result is not None:
            self.result_viewer.set_crosshair(row, col)
            
    def _export_result(self):
        """导出结果"""
        if self.classification_result is None:
            QMessageBox.warning(self, "警告", "没有可导出的结果")
            return
            
        filepath, _ = QFileDialog.getSaveFileName(
            self,
            "导出分类结果",
            "",
            "PNG图像 (*.png);;TIFF图像 (*.tif);;Numpy数组 (*.npy)"
        )
        
        if not filepath:
            return
            
        try:
            ext = os.path.splitext(filepath)[1].lower()
            if ext == '.png':
                self.result_processor.export_result(filepath, 'png')
            elif ext in ['.tif', '.tiff']:
                self.result_processor.export_result(filepath, 'tiff')
            elif ext == '.npy':
                self.result_processor.export_result(filepath, 'raw')
            else:
                self.result_processor.export_result(filepath, 'png')
                
            QMessageBox.information(self, "成功", f"结果已导出到:\n{filepath}")
            
        except Exception as e:
            QMessageBox.critical(self, "错误", f"导出失败:\n{str(e)}")
            
    def _export_stats(self):
        """导出统计信息"""
        if self.classification_result is None:
            QMessageBox.warning(self, "警告", "没有可导出的统计信息")
            return
            
        filepath, _ = QFileDialog.getSaveFileName(
            self,
            "导出统计信息",
            "",
            "文本文件 (*.txt)"
        )
        
        if not filepath:
            return
            
        try:
            self.result_processor.export_statistics(filepath)
            QMessageBox.information(self, "成功", f"统计信息已导出到:\n{filepath}")
        except Exception as e:
            QMessageBox.critical(self, "错误", f"导出失败:\n{str(e)}")
            
    def _show_about(self):
        """显示关于对话框"""
        QMessageBox.about(
            self,
            "关于 HighLight",
            """
            <div style='text-align: center; padding: 10px;'>
                <h2 style='color: #5a67d8; margin-bottom: 5px;'>✨ HighLight</h2>
                <p style='color: #64748b; font-size: 14px;'>高光谱图像智能分析软件</p>
                <p style='color: #94a3b8; font-size: 12px;'>版本 2.0.0</p>
            </div>
            <hr style='border: none; border-top: 1px solid #e2e8f0; margin: 15px 0;'>
            <p style='color: #475569; font-size: 13px;'><b>核心功能：</b></p>
            <ul style='color: #64748b; font-size: 12px; line-height: 1.8;'>
                <li>📂 支持 ENVI、HDF5、GeoTIFF、MAT 等多种格式</li>
                <li>🧠 基于深度学习的像素级智能分类</li>
                <li>📈 交互式光谱曲线分析</li>
                <li>🎨 分类结果可视化与多格式导出</li>
                <li>⚡ GPU 加速推理支持</li>
            </ul>
            <hr style='border: none; border-top: 1px solid #e2e8f0; margin: 15px 0;'>
            <p style='color: #94a3b8; font-size: 11px; text-align: center;'>
                基于 PyQt5 + PyTorch 构建
            </p>
            """
        )
        
    def closeEvent(self, event):
        """关闭事件"""
        reply = QMessageBox.question(
            self, '确认退出',
            '确定要退出程序吗？',
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            event.accept()
        else:
            event.ignore()
