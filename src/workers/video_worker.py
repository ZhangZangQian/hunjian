"""
视频处理Worker
单个视频处理工作线程
"""

import threading
from queue import Queue, Empty
from typing import Optional, Dict, Callable
import time
import traceback

from utils.logger import get_logger
from data.models import Task, TaskStatus


logger = get_logger("VideoWorker")


class VideoWorker(threading.Thread):
    """单个视频处理工作线程"""

    def __init__(
        self,
        worker_id: str,
        task_queue: Queue,
        manager: 'WorkerPoolManager'
    ):
        super().__init__(daemon=True)
        self.worker_id = worker_id
        self.task_queue = task_queue
        self.manager = manager
        self.current_task: Optional[Task] = None
        self.is_running = False
        self.is_paused = False
        self.lock = threading.Lock()

        logger.info(f"{self.worker_id} 初始化完成")

    def run(self):
        """工作线程主循环"""
        self.is_running = True
        logger.info(f"{self.worker_id} 开始运行")

        while self.is_running:
            try:
                # 检查暂停状态
                if self.is_paused:
                    time.sleep(0.5)
                    continue

                # 从队列获取任务(超时1秒)
                try:
                    task = self.task_queue.get(timeout=1)
                except Empty:
                    # 队列空闲,继续等待
                    continue

                with self.lock:
                    self.current_task = task

                logger.info(f"{self.worker_id} 开始处理任务: {task.task_id}")

                # 执行任务流水线
                try:
                    result = self._execute_pipeline(task)
                    logger.info(f"{self.worker_id} 任务完成: {task.task_id}")

                    # 通知管理器任务完成
                    if self.manager:
                        self.manager.on_task_completed(self.worker_id, task.task_id)

                except Exception as e:
                    error_msg = f"{str(e)}\n{traceback.format_exc()}"
                    logger.error(f"{self.worker_id} 任务失败: {task.task_id}, 错误: {e}")

                    # 通知管理器任务失败
                    if self.manager:
                        self.manager.on_task_failed(self.worker_id, task.task_id, error_msg)

                finally:
                    with self.lock:
                        self.current_task = None
                    self.task_queue.task_done()

            except Exception as e:
                logger.error(f"{self.worker_id} 发生未捕获异常: {e}")
                time.sleep(1)  # 避免快速循环

        logger.info(f"{self.worker_id} 已停止")

    def _execute_pipeline(self, task: Task) -> Dict:
        """
        执行完整的视频处理流水线

        流水线步骤:
        1. 音频提取 (10%)
        2. 语音识别 (30%)
        3. 场景分析 (20%)
        4. 生成剪辑方案 (15%)
        5. 执行视频剪辑 (20%)
        6. 生成字幕 (5%)
        """
        pipeline_steps = [
            ("音频提取", self._extract_audio, 10),
            ("语音识别", self._transcribe_audio, 30),
            ("场景分析", self._analyze_scenes, 20),
            ("生成剪辑方案", self._generate_edit_plan, 15),
            ("执行视频剪辑", self._execute_editing, 20),
            ("生成字幕", self._generate_subtitles, 5)
        ]

        total_progress = 0
        results = {}

        for step_name, step_func, weight in pipeline_steps:
            logger.info(f"{self.worker_id} 执行步骤: {step_name}")

            start_time = time.time()
            step_result = step_func(task)
            duration = time.time() - start_time

            results[step_name] = {
                "result": step_result,
                "duration": duration
            }

            total_progress += weight
            logger.debug(f"{self.worker_id} {step_name} 完成,进度={total_progress}%")

        return results

    def _extract_audio(self, task: Task) -> dict:
        """音频提取步骤"""
        # TODO: 实际实现音频提取逻辑
        time.sleep(0.5)  # 模拟处理
        return {"audio_path": "temp/audio/sample.wav"}

    def _transcribe_audio(self, task: Task) -> dict:
        """语音识别步骤"""
        # TODO: 实际实现语音识别逻辑
        time.sleep(1)  # 模拟处理
        return {
            "text": "待货区商品介绍",
            "segments": []
        }

    def _analyze_scenes(self, task: Task) -> dict:
        """场景分析步骤"""
        # TODO: 实际实现场景分析逻辑
        time.sleep(0.8)  # 模拟处理
        return {
            "scene_changes": [],
            "face_appearances": []
        }

    def _generate_edit_plan(self, task: Task) -> dict:
        """生成剪辑方案步骤"""
        # TODO: 实际实现剪辑方案生成逻辑
        time.sleep(0.3)  # 模拟处理
        return {
            "segments": [],
            "total_duration": 0
        }

    def _execute_editing(self, task: Task) -> dict:
        """执行视频剪辑步骤"""
        # TODO: 实际实现视频剪辑逻辑
        time.sleep(1.5)  # 模拟处理
        return {
            "output_path": "output/result.mp4"
        }

    def _generate_subtitles(self, task: Task) -> dict:
        """生成字幕步骤"""
        # TODO: 实际实现字幕生成逻辑
        time.sleep(0.3)  # 模拟处理
        return {
            "subtitle_path": "output/result.srt"
        }

    def is_busy(self) -> bool:
        """检查Worker是否繁忙"""
        with self.lock:
            return self.current_task is not None

    def get_state(self) -> Dict:
        """获取Worker状态"""
        with self.lock:
            state = {
                "worker_id": self.worker_id,
                "is_running": self.is_running,
                "is_paused": self.is_paused,
                "is_busy": self.current_task is not None,
                "current_task": self.current_task.task_id if self.current_task else None
            }
        return state

    def pause(self):
        """暂停Worker"""
        self.is_paused = True
        logger.info(f"{self.worker_id} 已暂停")

    def resume(self):
        """恢复Worker"""
        self.is_paused = False
        logger.info(f"{self.worker_id} 已恢复")

    def stop(self):
        """停止Worker"""
        self.is_running = False
        logger.info(f"{self.worker_id} 停止信号已发送")
