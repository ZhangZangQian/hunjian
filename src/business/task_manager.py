"""
任务管理器与状态机
管理视频处理任务的生命周期
"""

import uuid
from typing import Dict, List, Optional
from queue import PriorityQueue
from datetime import datetime

from data.models import Task, TaskStatus
from data.repositories import TaskRepository
from utils.logger import get_logger


logger = get_logger("TaskManager")


class StateManager:
    """任务状态机管理"""

    # 状态转换规则
    TRANSITIONS = {
        TaskStatus.PENDING: [TaskStatus.QUEUED, TaskStatus.CANCELLED],
        TaskStatus.QUEUED: [TaskStatus.PROCESSING, TaskStatus.CANCELLED],
        TaskStatus.PROCESSING: [TaskStatus.PAUSED, TaskStatus.COMPLETED, TaskStatus.FAILED],
        TaskStatus.PAUSED: [TaskStatus.PROCESSING, TaskStatus.CANCELLED],
        TaskStatus.COMPLETED: [],  # 终态
        TaskStatus.FAILED: [],     # 终态
        TaskStatus.CANCELLED: []   # 终态
    }

    @classmethod
    def can_transition(cls, from_state: TaskStatus, to_state: TaskStatus) -> bool:
        """检查状态转换是否合法"""
        return to_state in cls.TRANSITIONS.get(from_state, [])

    @classmethod
    def validate_transition(cls, from_state: TaskStatus, to_state: TaskStatus):
        """验证状态转换,不合法则抛出异常"""
        if not cls.can_transition(from_state, to_state):
            raise ValueError(
                f"非法的状态转换: {from_state.value} -> {to_state.value}"
            )


class TaskManager:
    """核心任务调度管理"""

    def __init__(self, db_path: str = "data/app_data.db"):
        self.repository = TaskRepository(db_path)
        self.task_queue = PriorityQueue()
        self.active_tasks: Dict[str, Task] = {}
        self.event_callbacks = []

    def create_task(
        self,
        video_path: str,
        video_name: Optional[str] = None,
        video_duration: Optional[float] = None,
        file_size: Optional[int] = None
    ) -> Task:
        """
        创建新任务

        Args:
            video_path: 视频文件路径
            video_name: 视频文件名
            video_duration: 视频时长(秒)
            file_size: 文件大小(字节)

        Returns:
            Task: 创建的任务对象
        """
        import os
        from pathlib import Path

        # 自动提取文件名
        if video_name is None:
            video_name = Path(video_path).name

        # 自动获取文件大小
        if file_size is None and os.path.exists(video_path):
            file_size = os.path.getsize(video_path)

        # 生成任务ID
        task_id = str(uuid.uuid4())

        # 创建任务对象
        task = Task(
            task_id=task_id,
            video_path=video_path,
            video_name=video_name,
            video_duration=video_duration,
            file_size=file_size,
            status=TaskStatus.PENDING
        )

        # 保存到数据库
        self.repository.create_task(task)
        self.active_tasks[task_id] = task

        logger.info(f"创建任务: {task_id} - {video_name}")

        # 触发事件
        self._emit_event("task_created", task)

        return task

    def submit_task(self, task_id: str, priority: int = 0) -> bool:
        """
        提交任务到队列

        Args:
            task_id: 任务ID
            priority: 优先级(数字越小优先级越高)

        Returns:
            是否提交成功
        """
        task = self.repository.get_task(task_id)
        if not task:
            logger.error(f"任务不存在: {task_id}")
            return False

        # 验证状态转换
        try:
            StateManager.validate_transition(task.status, TaskStatus.QUEUED)
        except ValueError as e:
            logger.error(str(e))
            return False

        # 更新状态
        self.repository.update_task_status(task_id, TaskStatus.QUEUED)

        # 加入优先级队列
        self.task_queue.put((priority, datetime.now(), task_id))

        logger.info(f"任务已入队: {task_id}, 优先级={priority}")

        # 触发事件
        self._emit_event("task_queued", task)

        return True

    def update_task_status(
        self,
        task_id: str,
        status: TaskStatus,
        progress: Optional[int] = None,
        error_message: Optional[str] = None,
        worker_id: Optional[str] = None
    ) -> bool:
        """更新任务状态"""
        task = self.repository.get_task(task_id)
        if not task:
            return False

        # 验证状态转换
        try:
            StateManager.validate_transition(task.status, status)
        except ValueError as e:
            logger.warning(str(e))
            # 对于某些转换,允许强制更新(如错误恢复)
            if status not in [TaskStatus.FAILED, TaskStatus.CANCELLED]:
                return False

        # 更新数据库
        self.repository.update_task_status(
            task_id,
            status,
            progress=progress,
            error_message=error_message,
            worker_id=worker_id
        )

        # 更新内存缓存
        if task_id in self.active_tasks:
            task = self.repository.get_task(task_id)
            self.active_tasks[task_id] = task

        logger.info(f"任务状态更新: {task_id} -> {status.value}")

        # 触发事件
        self._emit_event("task_status_changed", task)

        return True

    def get_task(self, task_id: str) -> Optional[Task]:
        """获取任务"""
        # 优先从内存获取
        if task_id in self.active_tasks:
            return self.active_tasks[task_id]

        # 从数据库获取
        return self.repository.get_task(task_id)

    def get_active_tasks(self) -> List[Task]:
        """获取所有活动任务"""
        return self.repository.get_active_tasks()

    def cancel_task(self, task_id: str) -> bool:
        """取消任务"""
        return self.update_task_status(task_id, TaskStatus.CANCELLED)

    def delete_task(self, task_id: str) -> bool:
        """删除任务"""
        self.repository.delete_task(task_id)
        if task_id in self.active_tasks:
            del self.active_tasks[task_id]

        logger.info(f"任务已删除: {task_id}")
        return True

    def register_event_callback(self, callback):
        """注册事件回调"""
        self.event_callbacks.append(callback)

    def _emit_event(self, event_type: str, task: Task):
        """触发事件"""
        for callback in self.event_callbacks:
            try:
                callback(event_type, task)
            except Exception as e:
                logger.error(f"事件回调失败: {e}")


# 全局任务管理器实例
_task_manager = None


def get_task_manager() -> TaskManager:
    """获取全局任务管理器"""
    global _task_manager
    if _task_manager is None:
        _task_manager = TaskManager()
    return _task_manager


if __name__ == "__main__":
    # 测试任务管理器
    from data.database import init_database

    init_database("test_tasks.db")
    manager = TaskManager("test_tasks.db")

    # 创建任务
    task = manager.create_task(
        video_path="/path/to/video.mp4",
        video_name="test_video.mp4"
    )
    print(f"创建任务: {task.task_id}")

    # 提交任务
    manager.submit_task(task.task_id)

    # 更新状态
    manager.update_task_status(task.task_id, TaskStatus.PROCESSING, progress=50)

    # 获取任务
    updated_task = manager.get_task(task.task_id)
    print(f"任务状态: {updated_task.status.value}, 进度: {updated_task.progress}%")
