"""
工作池管理器
管理5个并发Worker处理视频任务
"""

from queue import Queue, Empty
from typing import List, Dict, Optional, TYPE_CHECKING
import threading
import time

from utils.logger import get_logger
from data.models import Task

if TYPE_CHECKING:
    from .video_worker import VideoWorker


logger = get_logger("WorkerPoolManager")


class WorkerPoolManager:
    """工作池管理器 - 核心并发控制"""

    def __init__(self, pool_size: int = 5):
        self.pool_size = pool_size
        self.workers: List['VideoWorker'] = []
        self.task_queue = Queue()
        self.active_count = 0
        self.is_running = False
        self.lock = threading.Lock()
        logger.info(f"工作池管理器初始化,大小={pool_size}")

    def initialize_pool(self):
        """初始化工作池"""
        logger.info("开始初始化工作池...")

        # 延迟导入避免循环依赖
        from .video_worker import VideoWorker

        for i in range(self.pool_size):
            worker = VideoWorker(
                worker_id=f"Worker-{i+1}",
                task_queue=self.task_queue,
                manager=self
            )
            self.workers.append(worker)
            logger.debug(f"Worker-{i+1} 已创建")

        self.is_running = True

        # 启动所有Worker线程
        for worker in self.workers:
            worker.start()

        logger.info(f"工作池初始化完成,{self.pool_size}个Worker已启动")

    def submit_task(self, task: Task) -> bool:
        """
        提交任务到工作池

        Args:
            task: 任务对象

        Returns:
            提交成功返回True
        """
        if not self.is_running:
            logger.error("工作池未运行,无法提交任务")
            return False

        try:
            self.task_queue.put(task)
            logger.info(f"任务已提交到队列: {task.task_id}")
            return True
        except Exception as e:
            logger.error(f"任务提交失败: {e}")
            return False

    def get_pool_status(self) -> Dict:
        """获取工作池状态"""
        active_workers = sum(1 for w in self.workers if w.is_busy())
        idle_workers = self.pool_size - active_workers

        return {
            "total_workers": self.pool_size,
            "active_workers": active_workers,
            "idle_workers": idle_workers,
            "queued_tasks": self.task_queue.qsize(),
            "worker_states": [w.get_state() for w in self.workers]
        }

    def pause_all(self):
        """暂停所有Worker"""
        logger.info("暂停所有Worker")
        for worker in self.workers:
            worker.pause()

    def resume_all(self):
        """恢复所有Worker"""
        logger.info("恢复所有Worker")
        for worker in self.workers:
            worker.resume()

    def shutdown(self):
        """关闭工作池"""
        logger.info("开始关闭工作池...")
        self.is_running = False

        # 停止所有Worker
        for worker in self.workers:
            worker.stop()

        # 等待所有Worker结束
        for worker in self.workers:
            worker.join(timeout=5)

        logger.info("工作池已关闭")

    def on_task_completed(self, worker_id: str, task_id: str):
        """任务完成回调"""
        with self.lock:
            self.active_count = max(0, self.active_count - 1)
        logger.info(f"{worker_id} 完成任务: {task_id}")

    def on_task_failed(self, worker_id: str, task_id: str, error: str):
        """任务失败回调"""
        with self.lock:
            self.active_count = max(0, self.active_count - 1)
        logger.error(f"{worker_id} 任务失败 {task_id}: {error}")
