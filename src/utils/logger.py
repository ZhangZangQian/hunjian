"""
日志与监控系统
提供统一的日志记录和性能监控能力
"""

import logging
import sys
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Dict, List
from datetime import datetime
import psutil
from collections import defaultdict


class ColoredFormatter(logging.Formatter):
    """彩色日志格式化器"""

    # ANSI颜色代码
    COLORS = {
        'DEBUG': '\033[36m',    # 青色
        'INFO': '\033[32m',     # 绿色
        'WARNING': '\033[33m',  # 黄色
        'ERROR': '\033[31m',    # 红色
        'CRITICAL': '\033[35m', # 紫色
        'RESET': '\033[0m'      # 重置
    }

    def format(self, record):
        # 添加颜色
        if hasattr(sys.stdout, 'isatty') and sys.stdout.isatty():
            levelname = record.levelname
            if levelname in self.COLORS:
                record.levelname = f"{self.COLORS[levelname]}{levelname}{self.COLORS['RESET']}"

        return super().format(record)


class LoggerManager:
    """日志管理器"""

    def __init__(self, log_dir: str = "data/logs"):
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(parents=True, exist_ok=True)
        self.loggers = {}

    def setup_logger(
        self,
        name: str,
        level: int = logging.INFO,
        log_file: str = "app.log"
    ) -> logging.Logger:
        """配置日志记录器"""

        # 如果已存在,直接返回
        if name in self.loggers:
            return self.loggers[name]

        logger = logging.getLogger(name)
        logger.setLevel(logging.DEBUG)  # 设置为DEBUG以捕获所有级别
        logger.propagate = False

        # 清除现有处理器
        logger.handlers.clear()

        # 文件处理器 - 自动滚动
        file_handler = RotatingFileHandler(
            self.log_dir / log_file,
            maxBytes=10*1024*1024,  # 10MB
            backupCount=5,
            encoding='utf-8'
        )
        file_handler.setLevel(logging.DEBUG)

        # 控制台处理器
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(level)

        # 日志格式
        file_formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - '
            '[%(filename)s:%(lineno)d] - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )

        console_formatter = ColoredFormatter(
            '%(asctime)s - %(levelname)s - %(message)s',
            datefmt='%H:%M:%S'
        )

        file_handler.setFormatter(file_formatter)
        console_handler.setFormatter(console_formatter)

        logger.addHandler(file_handler)
        logger.addHandler(console_handler)

        self.loggers[name] = logger
        return logger

    def get_logger(self, name: str) -> logging.Logger:
        """获取日志记录器"""
        if name not in self.loggers:
            return self.setup_logger(name)
        return self.loggers[name]


class PerformanceMonitor:
    """性能监控器"""

    def __init__(self):
        self.metrics = defaultdict(list)
        self.start_time = datetime.now()

    def record_execution_time(self, operation: str, duration: float):
        """记录操作耗时"""
        self.metrics[f"{operation}_time"].append(duration)

    def record_memory_usage(self):
        """记录内存使用"""
        process = psutil.Process()
        memory_mb = process.memory_info().rss / 1024 / 1024
        self.metrics["memory_mb"].append(memory_mb)

    def record_cpu_usage(self):
        """记录CPU使用率"""
        cpu_percent = psutil.cpu_percent(interval=1)
        self.metrics["cpu_percent"].append(cpu_percent)

    def get_statistics(self) -> Dict:
        """获取统计数据"""
        stats = {}
        for key, values in self.metrics.items():
            if values:
                stats[key] = {
                    "count": len(values),
                    "mean": sum(values) / len(values),
                    "min": min(values),
                    "max": max(values)
                }
        return stats

    def export_report(self, filepath: str):
        """导出性能报告"""
        import json

        stats = self.get_statistics()
        stats["start_time"] = self.start_time.isoformat()
        stats["end_time"] = datetime.now().isoformat()

        with open(filepath, "w", encoding='utf-8') as f:
            json.dump(stats, f, indent=2, ensure_ascii=False)

    def print_summary(self):
        """打印性能摘要"""
        stats = self.get_statistics()

        print("\n=== 性能监控摘要 ===")
        for key, data in stats.items():
            print(f"{key}:")
            print(f"  数量: {data['count']}")
            print(f"  平均: {data['mean']:.2f}")
            print(f"  最小: {data['min']:.2f}")
            print(f"  最大: {data['max']:.2f}")


class ExceptionMonitor:
    """异常监控器"""

    def __init__(self, threshold: int = 10):
        self.error_counts = defaultdict(int)
        self.error_threshold = threshold
        self.logger = LoggerManager().get_logger("ExceptionMonitor")

    def record_exception(self, exception: Exception, context: str):
        """记录异常"""
        error_type = type(exception).__name__
        self.error_counts[error_type] += 1

        # 记录日志
        self.logger.error(
            f"{error_type} in {context}: {str(exception)}",
            exc_info=True
        )

        # 检查是否需要告警
        if self.error_counts[error_type] >= self.error_threshold:
            self._trigger_alert(error_type)

    def _trigger_alert(self, error_type: str):
        """触发告警"""
        self.logger.critical(
            f"严重告警: {error_type} 已发生 "
            f"{self.error_counts[error_type]} 次"
        )

    def get_error_summary(self) -> Dict[str, int]:
        """获取错误摘要"""
        return dict(self.error_counts)


# 全局日志管理器实例
_logger_manager = None
_performance_monitor = None
_exception_monitor = None


def get_logger(name: str) -> logging.Logger:
    """获取全局日志记录器"""
    global _logger_manager
    if _logger_manager is None:
        _logger_manager = LoggerManager()
    return _logger_manager.get_logger(name)


def get_performance_monitor() -> PerformanceMonitor:
    """获取全局性能监控器"""
    global _performance_monitor
    if _performance_monitor is None:
        _performance_monitor = PerformanceMonitor()
    return _performance_monitor


def get_exception_monitor() -> ExceptionMonitor:
    """获取全局异常监控器"""
    global _exception_monitor
    if _exception_monitor is None:
        _exception_monitor = ExceptionMonitor()
    return _exception_monitor


if __name__ == "__main__":
    # 测试日志系统
    logger = get_logger("test")

    logger.debug("这是DEBUG信息")
    logger.info("这是INFO信息")
    logger.warning("这是WARNING信息")
    logger.error("这是ERROR信息")
    logger.critical("这是CRITICAL信息")

    # 测试性能监控
    monitor = get_performance_monitor()
    import time

    for i in range(3):
        start = time.time()
        time.sleep(0.1)
        monitor.record_execution_time("test_operation", time.time() - start)
        monitor.record_memory_usage()

    monitor.print_summary()

    # 测试异常监控
    exc_monitor = get_exception_monitor()
    try:
        raise ValueError("测试异常")
    except Exception as e:
        exc_monitor.record_exception(e, "test_context")

    print("\n错误摘要:", exc_monitor.get_error_summary())
