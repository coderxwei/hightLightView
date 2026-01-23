"""
HighLight - 高光谱图像分析软件
主程序入口
"""
import os
import sys

# 解决 OpenMP 库冲突问题（PyTorch 和 NumPy/SciPy 可能各自带有 libiomp5md.dll）
os.environ['KMP_DUPLICATE_LIB_OK'] = 'TRUE'

# 添加项目根目录到路径
project_root = os.path.dirname(os.path.abspath(__file__))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont

from config.settings import get_settings, save_settings
from infrastructure.logging import setup_logging, get_logger


def setup_high_dpi():
    """设置高DPI支持"""
    if hasattr(Qt, 'AA_EnableHighDpiScaling'):
        QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    if hasattr(Qt, 'AA_UseHighDpiPixmaps'):
        QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)


def get_stylesheet() -> str:
    """获取应用程序样式表 - 现代化设计"""
    return """
    /* ============ 全局样式 ============ */
    QMainWindow {
        background-color: #f5f7fa;
    }
    
    QWidget {
        font-family: "Microsoft YaHei UI", "Segoe UI", sans-serif;
    }
    
    /* ============ 卡片式分组框 ============ */
    QGroupBox {
        font-weight: 600;
        font-size: 13px;
        color: #1a1a2e;
        border: none;
        border-radius: 12px;
        background-color: #ffffff;
        margin-top: 16px;
        padding: 20px 16px 16px 16px;
    }
    
    QGroupBox::title {
        subcontrol-origin: margin;
        left: 16px;
        top: 8px;
        padding: 0 8px;
        background-color: #ffffff;
    }
    
    /* ============ 主要按钮 ============ */
    QPushButton {
        background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                                    stop:0 #667eea, stop:1 #5a67d8);
        color: white;
        border: none;
        padding: 8px 20px;
        border-radius: 8px;
        font-weight: 600;
        font-size: 13px;
        min-width: 80px;
    }
    
    QPushButton:hover {
        background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                                    stop:0 #7c8ff5, stop:1 #667eea);
    }
    
    QPushButton:pressed {
        background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                                    stop:0 #5a67d8, stop:1 #4c51bf);
    }
    
    QPushButton:disabled {
        background: #d1d5db;
        color: #9ca3af;
    }
    
    /* 成功按钮样式 */
    QPushButton#runBtn {
        background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                                    stop:0 #48bb78, stop:1 #38a169);
    }
    
    QPushButton#runBtn:hover {
        background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                                    stop:0 #68d391, stop:1 #48bb78);
    }
    
    /* ============ 工具栏 ============ */
    QToolBar {
        background-color: #ffffff;
        border: none;
        border-bottom: 1px solid #e2e8f0;
        spacing: 8px;
        padding: 8px 12px;
    }
    
    QToolBar::separator {
        width: 1px;
        background-color: #e2e8f0;
        margin: 4px 8px;
    }
    
    /* ============ 状态栏 ============ */
    QStatusBar {
        background-color: #ffffff;
        border-top: 1px solid #e2e8f0;
        padding: 4px 12px;
        color: #64748b;
        font-size: 12px;
    }
    
    QStatusBar QLabel {
        color: #64748b;
        padding: 0 8px;
    }
    
    /* ============ 进度条 ============ */
    QProgressBar {
        border: none;
        border-radius: 6px;
        background-color: #e2e8f0;
        text-align: center;
        font-size: 11px;
        color: #475569;
        height: 12px;
    }
    
    QProgressBar::chunk {
        background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                                    stop:0 #667eea, stop:1 #48bb78);
        border-radius: 6px;
    }
    
    /* ============ 滚动区域 ============ */
    QScrollArea {
        border: 1px solid #e2e8f0;
        border-radius: 8px;
        background-color: #fafbfc;
    }
    
    QScrollBar:vertical {
        border: none;
        background-color: #f1f5f9;
        width: 10px;
        border-radius: 5px;
        margin: 2px;
    }
    
    QScrollBar::handle:vertical {
        background-color: #cbd5e1;
        border-radius: 5px;
        min-height: 30px;
    }
    
    QScrollBar::handle:vertical:hover {
        background-color: #94a3b8;
    }
    
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
        height: 0;
    }
    
    QScrollBar:horizontal {
        border: none;
        background-color: #f1f5f9;
        height: 10px;
        border-radius: 5px;
        margin: 2px;
    }
    
    QScrollBar::handle:horizontal {
        background-color: #cbd5e1;
        border-radius: 5px;
        min-width: 30px;
    }
    
    QScrollBar::handle:horizontal:hover {
        background-color: #94a3b8;
    }
    
    QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
        width: 0;
    }
    
    /* ============ 文本编辑区域 ============ */
    QTextEdit {
        border: 1px solid #e2e8f0;
        border-radius: 8px;
        background-color: #ffffff;
        padding: 8px;
        font-size: 12px;
        line-height: 1.5;
    }
    
    QTextEdit:focus {
        border-color: #667eea;
    }
    
    /* ============ 输入控件 ============ */
    QSpinBox, QDoubleSpinBox {
        border: 1px solid #e2e8f0;
        border-radius: 6px;
        padding: 6px 10px;
        background-color: #ffffff;
        font-size: 13px;
        min-width: 60px;
    }
    
    QSpinBox:focus, QDoubleSpinBox:focus {
        border-color: #667eea;
    }
    
    QSpinBox::up-button, QDoubleSpinBox::up-button {
        border: none;
        border-left: 1px solid #e2e8f0;
        border-top-right-radius: 6px;
        width: 20px;
    }
    
    QSpinBox::down-button, QDoubleSpinBox::down-button {
        border: none;
        border-left: 1px solid #e2e8f0;
        border-bottom-right-radius: 6px;
        width: 20px;
    }
    
    QComboBox {
        border: 1px solid #e2e8f0;
        border-radius: 6px;
        padding: 6px 12px;
        background-color: #ffffff;
        font-size: 13px;
        min-width: 100px;
    }
    
    QComboBox:focus {
        border-color: #667eea;
    }
    
    QComboBox::drop-down {
        border: none;
        border-left: 1px solid #e2e8f0;
        width: 28px;
    }
    
    QComboBox QAbstractItemView {
        border: 1px solid #e2e8f0;
        border-radius: 6px;
        background-color: #ffffff;
        selection-background-color: #eef2ff;
        selection-color: #1a1a2e;
    }
    
    /* ============ 滑块 ============ */
    QSlider::groove:horizontal {
        border: none;
        height: 6px;
        background: #e2e8f0;
        border-radius: 3px;
    }
    
    QSlider::handle:horizontal {
        background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                                    stop:0 #667eea, stop:1 #5a67d8);
        border: 2px solid #ffffff;
        width: 16px;
        height: 16px;
        margin: -6px 0;
        border-radius: 9px;
    }
    
    QSlider::handle:horizontal:hover {
        background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                                    stop:0 #7c8ff5, stop:1 #667eea);
    }
    
    QSlider::sub-page:horizontal {
        background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                                    stop:0 #667eea, stop:1 #48bb78);
        border-radius: 3px;
    }
    
    /* ============ 菜单栏 ============ */
    QMenuBar {
        background-color: #ffffff;
        border-bottom: 1px solid #e2e8f0;
        padding: 4px 8px;
        font-size: 13px;
    }
    
    QMenuBar::item {
        padding: 6px 12px;
        border-radius: 6px;
        margin: 2px;
    }
    
    QMenuBar::item:selected {
        background-color: #eef2ff;
        color: #5a67d8;
    }
    
    QMenu {
        background-color: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 8px;
        padding: 6px;
    }
    
    QMenu::item {
        padding: 8px 24px;
        border-radius: 4px;
        margin: 2px 4px;
    }
    
    QMenu::item:selected {
        background-color: #eef2ff;
        color: #5a67d8;
    }
    
    QMenu::separator {
        height: 1px;
        background-color: #e2e8f0;
        margin: 6px 8px;
    }
    
    /* ============ 标签页 ============ */
    QTabWidget::pane {
        border: 1px solid #e2e8f0;
        border-radius: 8px;
        background-color: #ffffff;
        top: -1px;
    }
    
    QTabBar::tab {
        background-color: #f1f5f9;
        border: 1px solid #e2e8f0;
        border-bottom: none;
        padding: 10px 20px;
        margin-right: 4px;
        border-top-left-radius: 8px;
        border-top-right-radius: 8px;
        font-weight: 500;
    }
    
    QTabBar::tab:selected {
        background-color: #ffffff;
        color: #5a67d8;
        border-bottom: 2px solid #5a67d8;
    }
    
    QTabBar::tab:hover:!selected {
        background-color: #eef2ff;
    }
    
    /* ============ 复选框 ============ */
    QCheckBox {
        spacing: 8px;
        font-size: 13px;
    }
    
    QCheckBox::indicator {
        width: 18px;
        height: 18px;
        border: 2px solid #cbd5e1;
        border-radius: 4px;
        background-color: #ffffff;
    }
    
    QCheckBox::indicator:checked {
        background-color: #667eea;
        border-color: #667eea;
        image: url(data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iMTIiIGhlaWdodD0iMTIiIHZpZXdCb3g9IjAgMCAxMiAxMiIgZmlsbD0ibm9uZSIgeG1sbnM9Imh0dHA6Ly93d3cudzMub3JnLzIwMDAvc3ZnIj4KPHBhdGggZD0iTTEwIDNMNC41IDguNUwyIDYiIHN0cm9rZT0id2hpdGUiIHN0cm9rZS13aWR0aD0iMiIgc3Ryb2tlLWxpbmVjYXA9InJvdW5kIiBzdHJva2UtbGluZWpvaW49InJvdW5kIi8+Cjwvc3ZnPg==);
    }
    
    QCheckBox::indicator:hover {
        border-color: #667eea;
    }
    
    /* ============ 标签 ============ */
    QLabel {
        color: #374151;
        font-size: 13px;
    }
    
    /* ============ 分割器 ============ */
    QSplitter::handle {
        background-color: #e2e8f0;
    }
    
    QSplitter::handle:horizontal {
        width: 2px;
    }
    
    QSplitter::handle:vertical {
        height: 2px;
    }
    
    QSplitter::handle:hover {
        background-color: #667eea;
    }
    
    /* ============ 消息框 ============ */
    QMessageBox {
        background-color: #ffffff;
    }
    
    QMessageBox QLabel {
        font-size: 13px;
        color: #374151;
    }
    """


def main():
    """主函数"""
    # 设置日志
    setup_logging()
    logger = get_logger("main")
    logger.info("启动 HighLight 高光谱分析软件")
    
    # 设置高DPI支持
    setup_high_dpi()
    
    # 创建应用程序
    app = QApplication(sys.argv)
    
    # 加载配置
    settings = get_settings()
    
    # 设置应用程序信息
    app.setApplicationName("HighLight")
    app.setApplicationVersion("2.0.0")
    app.setOrganizationName("HighLight")
    
    # 设置默认字体
    font = QFont(settings.ui.font_family, settings.ui.font_size)
    app.setFont(font)
    
    # 设置样式
    app.setStyle(settings.ui.theme)
    app.setStyleSheet(get_stylesheet())
    
    # 创建并显示主窗口
    from ui.main_window import MainWindow
    window = MainWindow()
    window.resize(settings.ui.window_width, settings.ui.window_height)
    window.show()
    
    logger.info("主窗口已显示")
    
    # 运行应用程序
    exit_code = app.exec_()
    
    # 保存配置
    save_settings()
    logger.info("程序退出")
    
    sys.exit(exit_code)


if __name__ == '__main__':
    main()
