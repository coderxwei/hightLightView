"""
日志模块
"""
import os
import logging
from datetime import datetime
from typing import Optional


def setup_logging(log_dir: str = None, level: int = logging.INFO) -> None:
    """
    设置日志系统
    
    Args:
        log_dir: 日志目录
        level: 日志级别
    """
    if log_dir is None:
        app_data = os.getenv('APPDATA', os.path.expanduser('~'))
        log_dir = os.path.join(app_data, 'HighLight', 'logs')
        
    os.makedirs(log_dir, exist_ok=True)
    
    # 日志文件名
    log_file = os.path.join(
        log_dir, 
        f"highlight_{datetime.now().strftime('%Y%m%d')}.log"
    )
    
    # 配置根日志器
    logging.basicConfig(
        level=level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_file, encoding='utf-8'),
            logging.StreamHandler()
        ]
    )
    
    # 设置第三方库日志级别
    logging.getLogger('matplotlib').setLevel(logging.WARNING)
    logging.getLogger('PIL').setLevel(logging.WARNING)


def get_logger(name: str) -> logging.Logger:
    """
    获取日志器
    
    Args:
        name: 日志器名称
        
    Returns:
        日志器实例
    """
    return logging.getLogger(f"highlight.{name}")


class AnalysisLogger:
    """分析过程日志记录器"""
    
    def __init__(self, name: str):
        self.logger = get_logger(name)
        self.start_time: Optional[datetime] = None
        
    def start_analysis(self, description: str):
        """开始分析"""
        self.start_time = datetime.now()
        self.logger.info(f"开始分析: {description}")
        
    def log_progress(self, current: int, total: int, message: str = ""):
        """记录进度"""
        percentage = current / total * 100
        self.logger.debug(f"进度: {percentage:.1f}% ({current}/{total}) {message}")
        
    def end_analysis(self, success: bool = True, message: str = ""):
        """结束分析"""
        if self.start_time:
            duration = datetime.now() - self.start_time
            status = "成功" if success else "失败"
            self.logger.info(f"分析{status}, 耗时: {duration.total_seconds():.2f}秒 {message}")
        else:
            self.logger.info(f"分析结束 {message}")
            
    def log_error(self, error: Exception):
        """记录错误"""
        self.logger.error(f"分析错误: {str(error)}", exc_info=True)
