"""
数据库和仓储层单元测试
"""

import pytest
import os
import tempfile
import uuid
from datetime import datetime

from src.data.database import init_database
from src.data.repositories import TaskRepository, DatabaseError
from src.data.models import Task, TaskStatus, TaskStep, EditSegment, StepName


@pytest.fixture
def test_db():
    """创建临时测试数据库"""
    # 创建临时文件
    fd, db_path = tempfile.mkstemp(suffix='.db')
    os.close(fd)

    # 初始化数据库
    init_database(db_path)

    yield db_path

    # 清理临时文件
    try:
        os.unlink(db_path)
    except:
        pass


@pytest.fixture
def task_repo(test_db):
    """创建TaskRepository实例"""
    return TaskRepository(test_db)


@pytest.fixture
def sample_task():
    """创建示例任务"""
    return Task(
        task_id=str(uuid.uuid4()),
        video_path="/path/to/video.mp4",
        video_name="video.mp4",
        video_duration=300.0,
        file_size=1024 * 1024 * 100  # 100MB
    )


class TestDatabase:
    """数据库初始化测试"""

    def test_init_database(self, test_db):
        """测试数据库初始化"""
        assert os.path.exists(test_db)

        # 验证表存在
        import sqlite3
        conn = sqlite3.connect(test_db)
        cursor = conn.cursor()

        cursor.execute("""
            SELECT name FROM sqlite_master
            WHERE type='table'
            ORDER BY name
        """)
        tables = [row[0] for row in cursor.fetchall()]

        assert 'tasks' in tables
        assert 'task_steps' in tables
        assert 'edit_segments' in tables
        assert 'system_logs' in tables
        assert 'system_config' in tables

        conn.close()


class TestTaskRepository:
    """TaskRepository测试"""

    def test_create_task(self, task_repo, sample_task):
        """测试创建任务"""
        result = task_repo.create_task(sample_task)
        assert result is True

        # 验证任务已创建
        task = task_repo.get_task(sample_task.task_id)
        assert task is not None
        assert task.task_id == sample_task.task_id
        assert task.video_name == sample_task.video_name
        assert task.status == TaskStatus.PENDING

    def test_get_task_not_found(self, task_repo):
        """测试获取不存在的任务"""
        task = task_repo.get_task("non-existent-id")
        assert task is None

    def test_update_task_status(self, task_repo, sample_task):
        """测试更新任务状态"""
        task_repo.create_task(sample_task)

        # 更新为PROCESSING
        result = task_repo.update_task_status(
            sample_task.task_id,
            TaskStatus.PROCESSING,
            progress=50,
            worker_id="Worker-1"
        )
        assert result is True

        # 验证更新
        task = task_repo.get_task(sample_task.task_id)
        assert task.status == TaskStatus.PROCESSING
        assert task.progress == 50
        assert task.worker_id == "Worker-1"
        assert task.started_at is not None

    def test_update_task_with_error(self, task_repo, sample_task):
        """测试更新任务状态并记录错误"""
        task_repo.create_task(sample_task)

        result = task_repo.update_task_status(
            sample_task.task_id,
            TaskStatus.FAILED,
            error_message="测试错误"
        )
        assert result is True

        task = task_repo.get_task(sample_task.task_id)
        assert task.status == TaskStatus.FAILED
        assert task.error_message == "测试错误"
        assert task.completed_at is not None

    def test_get_active_tasks(self, task_repo):
        """测试获取活动任务"""
        # 创建多个任务
        task1 = Task(
            task_id=str(uuid.uuid4()),
            video_path="/path/1.mp4",
            video_name="1.mp4",
            status=TaskStatus.PENDING
        )
        task2 = Task(
            task_id=str(uuid.uuid4()),
            video_path="/path/2.mp4",
            video_name="2.mp4",
            status=TaskStatus.PROCESSING
        )
        task3 = Task(
            task_id=str(uuid.uuid4()),
            video_path="/path/3.mp4",
            video_name="3.mp4",
            status=TaskStatus.COMPLETED
        )

        task_repo.create_task(task1)
        task_repo.create_task(task2)
        task_repo.create_task(task3)

        # 获取活动任务
        active_tasks = task_repo.get_active_tasks()
        assert len(active_tasks) == 2
        assert all(t.status in [TaskStatus.PENDING, TaskStatus.PROCESSING, TaskStatus.QUEUED]
                  for t in active_tasks)

    def test_delete_task(self, task_repo, sample_task):
        """测试删除任务"""
        task_repo.create_task(sample_task)

        # 删除任务
        result = task_repo.delete_task(sample_task.task_id)
        assert result is True

        # 验证已删除
        task = task_repo.get_task(sample_task.task_id)
        assert task is None

    def test_create_task_step(self, task_repo, sample_task):
        """测试创建任务步骤"""
        task_repo.create_task(sample_task)

        step = TaskStep(
            step_id=None,
            task_id=sample_task.task_id,
            step_name=StepName.EXTRACT_AUDIO,
            status=TaskStatus.PROCESSING
        )

        result = task_repo.create_task_step(step)
        assert result is True

    def test_update_task_step(self, task_repo, sample_task):
        """测试更新任务步骤"""
        task_repo.create_task(sample_task)

        # 创建步骤
        step = TaskStep(
            step_id=None,
            task_id=sample_task.task_id,
            step_name=StepName.EXTRACT_AUDIO,
            status=TaskStatus.PROCESSING
        )
        task_repo.create_task_step(step)

        # 更新步骤
        result = task_repo.update_task_step(
            sample_task.task_id,
            StepName.EXTRACT_AUDIO,
            TaskStatus.COMPLETED,
            duration=10.5,
            result_data='{"success": true}'
        )
        assert result is True

    def test_create_edit_segment(self, task_repo, sample_task):
        """测试创建剪辑片段"""
        task_repo.create_task(sample_task)

        segment = EditSegment(
            segment_id=None,
            task_id=sample_task.task_id,
            start_time=10.0,
            end_time=30.0,
            reason="检测到关键词",
            keyword_match="待货区"
        )

        result = task_repo.create_edit_segment(segment)
        assert result is True

    def test_get_edit_segments(self, task_repo, sample_task):
        """测试获取剪辑片段"""
        task_repo.create_task(sample_task)

        # 创建多个片段
        segments = [
            EditSegment(None, sample_task.task_id, 10.0, 30.0, "片段1", "待货区"),
            EditSegment(None, sample_task.task_id, 50.0, 70.0, "片段2", "待货区"),
        ]

        for seg in segments:
            task_repo.create_edit_segment(seg)

        # 获取片段
        retrieved_segments = task_repo.get_edit_segments(sample_task.task_id)
        assert len(retrieved_segments) == 2
        assert retrieved_segments[0].start_time == 10.0
        assert retrieved_segments[1].start_time == 50.0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
