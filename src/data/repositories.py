"""
数据访问对象 (Repository)
提供对数据库的CRUD操作
"""

import sqlite3
from typing import List, Optional
from datetime import datetime
from contextlib import contextmanager

from .models import Task, TaskStatus, TaskStep, EditSegment, StepName


class DatabaseError(Exception):
    """数据库操作异常"""
    pass


class TaskRepository:
    """任务数据访问对象"""

    def __init__(self, db_path: str = "data/app_data.db"):
        self.db_path = db_path

    @contextmanager
    def _get_connection(self):
        """获取数据库连接上下文管理器"""
        conn = sqlite3.connect(self.db_path)
        try:
            yield conn
        except Exception as e:
            conn.rollback()
            raise DatabaseError(f"数据库操作失败: {str(e)}")
        finally:
            conn.close()

    def create_task(self, task: Task) -> bool:
        """创建新任务记录"""
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT INTO tasks (task_id, video_path, video_name,
                                     video_duration, file_size, status)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (
                    task.task_id,
                    task.video_path,
                    task.video_name,
                    task.video_duration,
                    task.file_size,
                    task.status.value
                ))
                conn.commit()
                return True
        except Exception as e:
            raise DatabaseError(f"创建任务失败: {str(e)}")

    def update_task_status(
        self,
        task_id: str,
        status: TaskStatus,
        progress: Optional[int] = None,
        error_message: Optional[str] = None,
        worker_id: Optional[str] = None
    ) -> bool:
        """更新任务状态"""
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()

                updates = ["status = ?"]
                params = [status.value]

                if progress is not None:
                    updates.append("progress = ?")
                    params.append(progress)

                if error_message:
                    updates.append("error_message = ?")
                    params.append(error_message)

                if worker_id:
                    updates.append("worker_id = ?")
                    params.append(worker_id)

                if status == TaskStatus.PROCESSING:
                    updates.append("started_at = ?")
                    params.append(datetime.now().isoformat())
                elif status in [TaskStatus.COMPLETED, TaskStatus.FAILED]:
                    updates.append("completed_at = ?")
                    params.append(datetime.now().isoformat())

                params.append(task_id)

                query = f"UPDATE tasks SET {', '.join(updates)} WHERE task_id = ?"
                cursor.execute(query, params)
                conn.commit()
                return True
        except Exception as e:
            raise DatabaseError(f"更新任务状态失败: {str(e)}")

    def get_task(self, task_id: str) -> Optional[Task]:
        """获取任务详情"""
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT * FROM tasks WHERE task_id = ?", (task_id,))
                row = cursor.fetchone()

                if row:
                    return Task.from_db_row(row)
                return None
        except Exception as e:
            raise DatabaseError(f"获取任务失败: {str(e)}")

    def get_active_tasks(self) -> List[Task]:
        """获取所有活动任务"""
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT * FROM tasks
                    WHERE status IN ('PENDING', 'PROCESSING', 'QUEUED')
                    ORDER BY created_at
                """)
                rows = cursor.fetchall()
                return [Task.from_db_row(row) for row in rows]
        except Exception as e:
            raise DatabaseError(f"获取活动任务失败: {str(e)}")

    def get_all_tasks(self) -> List[Task]:
        """获取所有任务"""
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT * FROM tasks ORDER BY created_at DESC")
                rows = cursor.fetchall()
                return [Task.from_db_row(row) for row in rows]
        except Exception as e:
            raise DatabaseError(f"获取所有任务失败: {str(e)}")

    def delete_task(self, task_id: str) -> bool:
        """删除任务"""
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("DELETE FROM tasks WHERE task_id = ?", (task_id,))
                cursor.execute("DELETE FROM task_steps WHERE task_id = ?", (task_id,))
                cursor.execute("DELETE FROM edit_segments WHERE task_id = ?", (task_id,))
                conn.commit()
                return True
        except Exception as e:
            raise DatabaseError(f"删除任务失败: {str(e)}")

    def create_task_step(self, step: TaskStep) -> bool:
        """创建任务步骤记录"""
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT INTO task_steps (task_id, step_name, status,
                                          started_at, result_data)
                    VALUES (?, ?, ?, ?, ?)
                """, (
                    step.task_id,
                    step.step_name.value,
                    step.status.value,
                    datetime.now().isoformat(),
                    step.result_data
                ))
                conn.commit()
                return True
        except Exception as e:
            raise DatabaseError(f"创建任务步骤失败: {str(e)}")

    def update_task_step(
        self,
        task_id: str,
        step_name: StepName,
        status: TaskStatus,
        duration: Optional[float] = None,
        result_data: Optional[str] = None
    ) -> bool:
        """更新任务步骤"""
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()

                updates = ["status = ?"]
                params = [status.value]

                if status in [TaskStatus.COMPLETED, TaskStatus.FAILED]:
                    updates.append("completed_at = ?")
                    params.append(datetime.now().isoformat())

                if duration is not None:
                    updates.append("duration = ?")
                    params.append(duration)

                if result_data:
                    updates.append("result_data = ?")
                    params.append(result_data)

                params.extend([task_id, step_name.value])

                query = f"""
                    UPDATE task_steps
                    SET {', '.join(updates)}
                    WHERE task_id = ? AND step_name = ?
                """
                cursor.execute(query, params)
                conn.commit()
                return True
        except Exception as e:
            raise DatabaseError(f"更新任务步骤失败: {str(e)}")

    def create_edit_segment(self, segment: EditSegment) -> bool:
        """创建剪辑片段记录"""
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT INTO edit_segments (task_id, start_time, end_time,
                                              reason, keyword_match)
                    VALUES (?, ?, ?, ?, ?)
                """, (
                    segment.task_id,
                    segment.start_time,
                    segment.end_time,
                    segment.reason,
                    segment.keyword_match
                ))
                conn.commit()
                return True
        except Exception as e:
            raise DatabaseError(f"创建剪辑片段失败: {str(e)}")

    def get_edit_segments(self, task_id: str) -> List[EditSegment]:
        """获取任务的所有剪辑片段"""
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT * FROM edit_segments
                    WHERE task_id = ?
                    ORDER BY start_time
                """, (task_id,))
                rows = cursor.fetchall()
                return [
                    EditSegment(
                        segment_id=row[0],
                        task_id=row[1],
                        start_time=row[2],
                        end_time=row[3],
                        reason=row[4],
                        keyword_match=row[5]
                    )
                    for row in rows
                ]
        except Exception as e:
            raise DatabaseError(f"获取剪辑片段失败: {str(e)}")
