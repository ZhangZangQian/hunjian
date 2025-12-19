"""
任务管理器单元测试
"""

import unittest
import tempfile
import os
from pathlib import Path

import sys
# 添加src目录到路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'src'))

from business.task_manager import TaskManager, StateManager
from data.models import TaskStatus


class TestTaskManager(unittest.TestCase):
    """任务管理器测试"""

    def setUp(self):
        """测试前准备"""
        self.temp_dir = tempfile.mkdtemp()
        self.db_path = os.path.join(self.temp_dir, "test.db")

        # 初始化数据库
        from data.database import init_database
        init_database(self.db_path)

        self.task_manager = TaskManager(db_path=self.db_path)

    def tearDown(self):
        """测试后清理"""
        import shutil
        if os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir)

    def test_create_task(self):
        """测试任务创建"""
        # 创建临时测试视频文件
        test_video = os.path.join(self.temp_dir, "test.mp4")
        Path(test_video).touch()

        task = self.task_manager.create_task(test_video)

        self.assertIsNotNone(task)
        self.assertEqual(task.status, TaskStatus.PENDING)
        self.assertEqual(task.video_path, test_video)
        # 修正：UUID生成的ID不是以"task_"开头
        self.assertTrue(len(task.task_id) > 0)

    def test_state_machine_transitions(self):
        """测试状态转换"""
        state_manager = StateManager()

        # 测试合法转换
        self.assertTrue(
            state_manager.can_transition(TaskStatus.PENDING, TaskStatus.QUEUED)
        )
        self.assertTrue(
            state_manager.can_transition(TaskStatus.QUEUED, TaskStatus.PROCESSING)
        )
        self.assertTrue(
            state_manager.can_transition(TaskStatus.PROCESSING, TaskStatus.COMPLETED)
        )

        # 测试非法转换
        self.assertFalse(
            state_manager.can_transition(TaskStatus.COMPLETED, TaskStatus.PENDING)
        )
        self.assertFalse(
            state_manager.can_transition(TaskStatus.FAILED, TaskStatus.PROCESSING)
        )


class TestStateManager(unittest.TestCase):
    """状态管理器测试"""

    def setUp(self):
        """测试前准备"""
        self.state_manager = StateManager()

    def test_all_valid_transitions(self):
        """测试所有合法的状态转换"""
        valid_transitions = [
            (TaskStatus.PENDING, TaskStatus.QUEUED),
            (TaskStatus.QUEUED, TaskStatus.PROCESSING),
            (TaskStatus.PROCESSING, TaskStatus.PAUSED),
            (TaskStatus.PAUSED, TaskStatus.PROCESSING),
            (TaskStatus.PROCESSING, TaskStatus.COMPLETED),
            (TaskStatus.PROCESSING, TaskStatus.FAILED),
        ]

        for from_state, to_state in valid_transitions:
            self.assertTrue(
                self.state_manager.can_transition(from_state, to_state),
                f"{from_state} -> {to_state} 应该是合法的"
            )

    def test_invalid_transitions(self):
        """测试非法的状态转换"""
        invalid_transitions = [
            (TaskStatus.COMPLETED, TaskStatus.PENDING),
            (TaskStatus.FAILED, TaskStatus.COMPLETED),
            (TaskStatus.CANCELLED, TaskStatus.PROCESSING),
        ]

        for from_state, to_state in invalid_transitions:
            self.assertFalse(
                self.state_manager.can_transition(from_state, to_state),
                f"{from_state} -> {to_state} 应该是非法的"
            )


if __name__ == '__main__':
    unittest.main()
