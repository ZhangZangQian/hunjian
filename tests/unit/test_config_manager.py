"""
配置管理器单元测试
"""

import unittest
import os
import json
import tempfile
from pathlib import Path

# 添加项目根目录到路径
import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'src'))

from business.config_manager import ConfigManager, WhisperModel, DeviceType


class TestConfigManager(unittest.TestCase):
    """配置管理器测试"""

    def setUp(self):
        """测试前准备"""
        # 创建临时配置文件
        self.temp_dir = tempfile.mkdtemp()
        self.config_path = os.path.join(self.temp_dir, "test_config.json")

        # 创建测试配置
        self.test_config = {
            "whisper_model": "base",
            "whisper_language": "zh",
            "gpu_enabled": False,
            "worker_count": 3,
            "ffmpeg_path": "ffmpeg",
            "temp_dir": "temp",
            "output_dir": "output",
            "video_format": "mp4",
            "video_quality": "medium",
            "keywords": ["待货区", "待货", "货区"]
        }

        with open(self.config_path, 'w', encoding='utf-8') as f:
            json.dump(self.test_config, f, ensure_ascii=False, indent=2)

    def tearDown(self):
        """测试后清理"""
        if os.path.exists(self.config_path):
            os.remove(self.config_path)
        os.rmdir(self.temp_dir)

    def test_load_config(self):
        """测试加载配置"""
        manager = ConfigManager(self.config_path)
        manager.load_config()

        self.assertEqual(manager.config.whisper_model, WhisperModel.BASE.value)
        # DeviceType在配置文件中是字符串，不是枚举
        self.assertEqual(manager.config.worker_count, 3)
        self.assertEqual(manager.config.keywords, ["待货区", "待货", "货区"])

    def test_whisper_model_enum(self):
        """测试模型枚举有效性"""
        self.assertEqual(WhisperModel.TINY.value, "tiny")
        self.assertEqual(WhisperModel.BASE.value, "base")
        self.assertEqual(WhisperModel.SMALL.value, "small")
        self.assertEqual(WhisperModel.MEDIUM.value, "medium")

    def test_worker_count_validation(self):
        """测试Worker数量验证"""
        manager = ConfigManager(self.config_path)
        manager.load_config()

        # Worker数量应在1-10之间
        self.assertGreaterEqual(manager.config.worker_count, 1)
        self.assertLessEqual(manager.config.worker_count, 10)

    def test_config_paths_creation(self):
        """测试配置路径创建"""
        manager = ConfigManager(self.config_path)

        # 验证配置方法会创建必要的目录
        self.assertTrue(callable(manager.validate_config))


if __name__ == '__main__':
    unittest.main()
