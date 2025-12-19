"""
FFmpeg执行器单元测试
"""

import unittest
import tempfile
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.processors.ffmpeg_executor import SafeFFmpegExecutor


class TestFFmpegExecutor(unittest.TestCase):
    """FFmpeg执行器测试"""

    def setUp(self):
        """测试前准备"""
        self.temp_dir = tempfile.mkdtemp()
        self.executor = SafeFFmpegExecutor(temp_dir=self.temp_dir)

    def test_parse_frame_rate_normal(self):
        """测试正常帧率解析"""
        # 测试分式格式
        fps = self.executor._parse_frame_rate("30/1")
        self.assertEqual(fps, 30.0)

        fps = self.executor._parse_frame_rate("24000/1001")
        self.assertAlmostEqual(fps, 23.976, places=2)

    def test_parse_frame_rate_decimal(self):
        """测试小数帧率解析"""
        fps = self.executor._parse_frame_rate("25.0")
        self.assertEqual(fps, 25.0)

    def test_parse_frame_rate_zero_denominator(self):
        """测试零分母情况"""
        fps = self.executor._parse_frame_rate("30/0")
        self.assertEqual(fps, 0.0)

    def test_parse_frame_rate_invalid(self):
        """测试无效输入"""
        fps = self.executor._parse_frame_rate("invalid")
        self.assertEqual(fps, 0.0)

        fps = self.executor._parse_frame_rate("")
        self.assertEqual(fps, 0.0)

    def test_sanitize_error(self):
        """测试错误消息脱敏"""
        error_msg = f"File not found: {Path.home()}/video.mp4"
        sanitized = self.executor._sanitize_error(error_msg)

        # 应该移除用户主目录路径
        self.assertNotIn(str(Path.home()), sanitized)
        self.assertIn("~", sanitized)

    def test_safe_env(self):
        """测试安全环境变量"""
        env = self.executor._get_safe_env()

        # 应该只包含必要的环境变量
        self.assertIn('PATH', env)
        self.assertIsInstance(env, dict)


if __name__ == '__main__':
    unittest.main()
