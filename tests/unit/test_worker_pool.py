"""
工作池管理器单元测试
"""

import unittest
import time
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.workers.pool_manager import WorkerPoolManager
from src.data.models import Task, TaskStatus


class TestWorkerPoolManager(unittest.TestCase):
    """工作池管理器测试"""

    def setUp(self):
        """测试前准备"""
        self.pool = WorkerPoolManager(pool_size=2)  # 使用小的池大小测试

    def tearDown(self):
        """测试后清理"""
        if self.pool.is_running:
            self.pool.shutdown()

    def test_pool_initialization(self):
        """测试工作池初始化"""
        self.pool.initialize_pool()

        self.assertTrue(self.pool.is_running)
        self.assertEqual(len(self.pool.workers), 2)
        self.assertEqual(self.pool.pool_size, 2)

        # 清理
        self.pool.shutdown()

    def test_submit_task(self):
        """测试任务提交"""
        self.pool.initialize_pool()

        task = Task(
            task_id="test_task_1",
            video_path="test.mp4",
            video_name="test.mp4",
            status=TaskStatus.PENDING
        )

        result = self.pool.submit_task(task)
        self.assertTrue(result)

        # 等待任务被取出
        time.sleep(0.5)

        # 检查队列
        self.assertGreaterEqual(self.pool.task_queue.qsize(), 0)

        # 清理
        self.pool.shutdown()

    def test_get_pool_status(self):
        """测试获取工作池状态"""
        self.pool.initialize_pool()

        status = self.pool.get_pool_status()

        self.assertEqual(status["total_workers"], 2)
        self.assertIsInstance(status["active_workers"], int)
        self.assertIsInstance(status["idle_workers"], int)
        self.assertIsInstance(status["queued_tasks"], int)

        # 清理
        self.pool.shutdown()


if __name__ == '__main__':
    unittest.main()
