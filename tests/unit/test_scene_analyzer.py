"""
场景分析器单元测试
"""

import unittest
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.processors.scene_analyzer import SceneAnalyzer


class TestSceneAnalyzer(unittest.TestCase):
    """场景分析器测试"""

    def setUp(self):
        """测试前准备"""
        self.analyzer = SceneAnalyzer()

    def test_find_nearest_scene_change_before(self):
        """测试向前查找最近场景切换点"""
        scene_changes = [
            {"time": 5.0, "frame": 150, "confidence": 50.0},
            {"time": 10.0, "frame": 300, "confidence": 60.0},
            {"time": 15.0, "frame": 450, "confidence": 55.0},
        ]

        # 查找12秒前最近的场景切换点
        result = self.analyzer.find_nearest_scene_change(
            target_time=12.0,
            scene_changes=scene_changes,
            direction="before",
            max_distance=5.0
        )

        self.assertEqual(result, 10.0)

    def test_find_nearest_scene_change_after(self):
        """测试向后查找最近场景切换点"""
        scene_changes = [
            {"time": 5.0, "frame": 150, "confidence": 50.0},
            {"time": 10.0, "frame": 300, "confidence": 60.0},
            {"time": 15.0, "frame": 450, "confidence": 55.0},
        ]

        # 查找8秒后最近的场景切换点
        result = self.analyzer.find_nearest_scene_change(
            target_time=8.0,
            scene_changes=scene_changes,
            direction="after",
            max_distance=5.0
        )

        self.assertEqual(result, 10.0)

    def test_find_nearest_scene_change_none(self):
        """测试未找到场景切换点"""
        scene_changes = [
            {"time": 5.0, "frame": 150, "confidence": 50.0},
        ]

        # 距离太远,应该返回None
        result = self.analyzer.find_nearest_scene_change(
            target_time=20.0,
            scene_changes=scene_changes,
            direction="before",
            max_distance=5.0
        )

        self.assertIsNone(result)


if __name__ == '__main__':
    unittest.main()
