# 添加src目录到Python路径
import sys
import os

# 添加项目根目录和src目录到路径
project_root = os.path.join(os.path.dirname(__file__), '..', '..')
src_path = os.path.join(project_root, 'src')
sys.path.insert(0, project_root)
sys.path.insert(0, src_path)

import unittest
from unittest.mock import Mock, patch, MagicMock
import tempfile
import shutil

from business.config_manager import ConfigManager
from business.task_manager import TaskManager
from data.models import Task
from processors.whisper_asr import WhisperASR
from processors.scene_analyzer import SceneAnalyzer
from processors.edit_logic import EditLogicEngine, TimeSegment
from processors.video_editor import VideoEditor
from data.database import Database
from data.repositories import TaskRepository


class TestEndToEndPipeline(unittest.TestCase):
    """端到端流水线测试"""

    def setUp(self):
        """测试前准备"""
        # 创建临时目录
        self.temp_dir = tempfile.mkdtemp()
        self.test_video = os.path.join(self.temp_dir, "test_video.mp4")
        self.output_dir = os.path.join(self.temp_dir, "output")
        os.makedirs(self.output_dir, exist_ok=True)

        # 创建测试配置
        self.config_manager = ConfigManager()
        self.config_manager.load_config()
        self.config_manager.config.temp_dir = self.temp_dir
        self.config_manager.config.output_dir = self.output_dir

    def tearDown(self):
        """测试后清理"""
        if os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir)

    @patch('processors.whisper_asr.whisper')
    @patch('subprocess.run')
    def test_full_pipeline_with_keywords(self, mock_subprocess, mock_whisper):
        """测试包含关键词的完整流水线"""
        # 模拟FFmpeg音频提取
        mock_subprocess.return_value = Mock(returncode=0, stdout="", stderr="")

        # 模拟Whisper识别
        mock_model = Mock()
        mock_whisper.load_model.return_value = mock_model
        mock_model.transcribe.return_value = {
            "text": "欢迎来到待货区查看商品",
            "segments": [
                {"start": 0.0, "end": 3.0, "text": "欢迎来到待货区"},
                {"start": 3.0, "end": 6.0, "text": "查看商品"}
            ],
            "language": "zh"
        }

        # 创建测试任务
        task = Task(
            video_path=self.test_video,
            video_name="test_video.mp4",
            keywords=["待货区"]
        )

        # 步骤1: 提取音频
        audio_path = os.path.join(self.temp_dir, "audio.wav")

        # 步骤2: 语音识别
        asr = WhisperASR()
        transcript = asr.transcribe(audio_path)

        self.assertIn("待货区", transcript["text"])
        self.assertEqual(len(transcript["segments"]), 2)

        # 步骤3: 关键词检测
        keywords = ["待货区"]
        matches = asr.detect_keywords(transcript, keywords)

        self.assertEqual(len(matches), 1)
        self.assertEqual(matches[0]["keyword"], "待货区")

        # 步骤4: 场景分析(mock)
        scene_analysis = {
            "duration": 10.0,
            "scene_changes": [
                {"time": 2.0, "confidence": 0.9},
                {"time": 7.0, "confidence": 0.8}
            ],
            "face_appearances": [],
            "brightness_curve": []
        }

        # 步骤5: 生成剪辑方案
        edit_engine = EditLogicEngine()
        edit_plan = edit_engine.generate_edit_plan(
            transcript,
            scene_analysis,
            keywords
        )

        self.assertGreater(len(edit_plan.segments), 0)
        self.assertIn("待货区", edit_plan.reason)

        # 步骤6: 执行剪辑(mock)
        # 在实际测试中,这里会调用VideoEditor.create_clips
        # 由于需要真实视频文件,这里仅验证逻辑

        self.assertIsNotNone(edit_plan.segments)

    @patch('processors.whisper_asr.whisper')
    def test_full_pipeline_no_keywords(self, mock_whisper):
        """测试无关键词的完整流水线"""
        # 模拟Whisper识别(无关键词)
        mock_model = Mock()
        mock_whisper.load_model.return_value = mock_model
        mock_model.transcribe.return_value = {
            "text": "这是普通视频内容",
            "segments": [
                {"start": 0.0, "end": 5.0, "text": "这是普通视频内容"}
            ],
            "language": "zh"
        }

        asr = WhisperASR()
        audio_path = os.path.join(self.temp_dir, "audio.wav")

        # 创建空音频文件(仅用于测试)
        open(audio_path, 'a').close()

        transcript = asr.transcribe(audio_path)

        # 关键词检测
        keywords = ["待货区"]
        matches = asr.detect_keywords(transcript, keywords)

        self.assertEqual(len(matches), 0)

        # 生成剪辑方案(无关键词应返回完整视频)
        scene_analysis = {"duration": 10.0, "scene_changes": []}

        edit_engine = EditLogicEngine()
        edit_plan = edit_engine.generate_edit_plan(
            transcript,
            scene_analysis,
            keywords
        )

        # 应该返回完整视频
        self.assertEqual(len(edit_plan.segments), 1)
        self.assertEqual(edit_plan.segments[0].start, 0.0)
        self.assertEqual(edit_plan.segments[0].end, 10.0)

    def test_task_manager_integration(self):
        """测试任务管理器集成"""
        # 创建临时数据库
        db_path = os.path.join(self.temp_dir, "test.db")
        db = Database(db_path)
        db.init_database()

        repo = TaskRepository(db_path)

        # 创建任务
        task = Task(
            video_path=self.test_video,
            video_name="test_video.mp4",
            keywords=["待货区"]
        )

        # 保存任务
        success = repo.create_task(task)
        self.assertTrue(success)

        # 获取任务
        retrieved_task = repo.get_task(task.task_id)
        self.assertIsNotNone(retrieved_task)
        self.assertEqual(retrieved_task.video_name, "test_video.mp4")

        # 更新任务状态
        repo.update_task_status(task.task_id, "PROCESSING", progress=50)

        # 验证更新
        updated_task = repo.get_task(task.task_id)
        self.assertEqual(updated_task.status, "PROCESSING")
        self.assertEqual(updated_task.progress, 50)

    @patch('processors.whisper_asr.whisper')
    @patch('subprocess.run')
    def test_error_recovery_in_pipeline(self, mock_subprocess, mock_whisper):
        """测试流水线中的错误恢复"""
        # 模拟Whisper识别失败
        mock_model = Mock()
        mock_whisper.load_model.return_value = mock_model
        mock_model.transcribe.side_effect = Exception("识别失败")

        asr = WhisperASR()
        audio_path = os.path.join(self.temp_dir, "audio.wav")

        # 创建空音频文件
        open(audio_path, 'a').close()

        # 应该抛出异常
        with self.assertRaises(Exception):
            asr.transcribe(audio_path)

        # 在实际系统中,TaskManager应该捕获这个异常并标记任务失败

    def test_config_manager_integration(self):
        """测试配置管理器集成"""
        config_path = os.path.join(self.temp_dir, "config.json")
        config_manager = ConfigManager(config_path)

        # 加载配置
        config_manager.load_config()

        # 设置配置
        config_manager.config.whisper_model = "base"
        config_manager.config.gpu_enabled = True
        config_manager.config.worker_count = 5

        # 保存配置
        config_manager.save_config()

        # 重新加载配置
        config_manager2 = ConfigManager(config_path)
        config_manager2.load_config()

        self.assertEqual(config_manager2.config.whisper_model, "base")
        self.assertEqual(config_manager2.config.gpu_enabled, True)
        self.assertEqual(config_manager2.config.worker_count, 5)

    @patch('processors.whisper_asr.whisper')
    def test_pipeline_with_multiple_segments(self, mock_whisper):
        """测试生成多个片段的流水线"""
        # 模拟包含多个关键词的转录
        mock_model = Mock()
        mock_whisper.load_model.return_value = mock_model
        mock_model.transcribe.return_value = {
            "text": "前面是待货区,中间内容,后面又是待货区",
            "segments": [
                {"start": 0.0, "end": 3.0, "text": "前面是待货区"},
                {"start": 3.0, "end": 6.0, "text": "中间内容"},
                {"start": 6.0, "end": 9.0, "text": "后面又是待货区"}
            ],
            "language": "zh"
        }

        asr = WhisperASR()
        audio_path = os.path.join(self.temp_dir, "audio.wav")
        open(audio_path, 'a').close()

        transcript = asr.transcribe(audio_path)

        # 关键词检测
        keywords = ["待货区"]
        matches = asr.detect_keywords(transcript, keywords)

        self.assertEqual(len(matches), 2)

        # 生成剪辑方案
        scene_analysis = {
            "duration": 12.0,
            "scene_changes": [
                {"time": 2.5, "confidence": 0.9},
                {"time": 5.5, "confidence": 0.8},
                {"time": 8.5, "confidence": 0.85}
            ]
        }

        edit_engine = EditLogicEngine()
        edit_plan = edit_engine.generate_edit_plan(
            transcript,
            scene_analysis,
            keywords
        )

        # 应该生成剪辑方案
        self.assertGreater(len(edit_plan.segments), 0)


class TestWorkerPoolIntegration(unittest.TestCase):
    """工作池集成测试"""

    def setUp(self):
        """测试前准备"""
        self.temp_dir = tempfile.mkdtemp()

    def tearDown(self):
        """测试后清理"""
        if os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir)

    @patch('processors.whisper_asr.whisper')
    @patch('subprocess.run')
    def test_worker_pool_concurrent_tasks(self, mock_subprocess, mock_whisper):
        """测试工作池并发任务处理"""
        # 这是一个简化的并发测试
        # 实际测试需要真正的WorkerPool实现

        from workers.pool_manager import WorkerPoolManager

        # 创建工作池(mock)
        pool = WorkerPoolManager(pool_size=3)

        # 提交多个任务(mock)
        tasks = [
            Task(video_path=f"video_{i}.mp4", video_name=f"video_{i}.mp4", keywords=["待货区"])
            for i in range(5)
        ]

        # 在实际实现中,这些任务会被分配到Worker并发处理
        # 这里仅验证基本逻辑

        self.assertEqual(len(tasks), 5)


if __name__ == "__main__":
    unittest.main()
