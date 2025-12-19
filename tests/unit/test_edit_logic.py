"""
剪辑逻辑引擎测试
"""

import unittest
from unittest.mock import Mock, patch
import sys
import os

# 添加src目录到Python路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'src'))

from processors.edit_logic import EditLogicEngine, TimeSegment, EditPlan


class TestTimeSegment(unittest.TestCase):
    """时间片段测试"""

    def test_create_segment(self):
        """测试创建时间片段"""
        segment = TimeSegment(start=10.5, end=20.5)
        self.assertEqual(segment.start, 10.5)
        self.assertEqual(segment.end, 20.5)

    def test_segment_duration(self):
        """测试获取片段时长"""
        segment = TimeSegment(start=10.0, end=20.0)
        self.assertEqual(segment.duration(), 10.0)

    def test_segment_overlaps(self):
        """测试片段重叠检测"""
        seg1 = TimeSegment(start=10.0, end=20.0)
        seg2 = TimeSegment(start=15.0, end=25.0)
        seg3 = TimeSegment(start=21.0, end=30.0)

        self.assertTrue(seg1.overlaps(seg2))
        self.assertFalse(seg1.overlaps(seg3))

    def test_segment_contains(self):
        """测试时间点包含检测"""
        segment = TimeSegment(start=10.0, end=20.0)

        self.assertTrue(segment.contains(15.0))
        self.assertTrue(segment.contains(10.0))  # 包含起点
        self.assertFalse(segment.contains(20.0))  # 不包含终点
        self.assertFalse(segment.contains(25.0))


class TestEditLogicEngine(unittest.TestCase):
    """剪辑逻辑引擎测试"""

    def setUp(self):
        """测试前准备"""
        self.engine = EditLogicEngine()

    def test_init(self):
        """测试初始化"""
        self.assertIsNotNone(self.engine)
        self.assertIsInstance(self.engine, EditLogicEngine)

    def test_find_keywords_single_match(self):
        """测试单个关键词查找"""
        transcript = {
            "segments": [
                {"start": 0.0, "end": 3.0, "text": "欢迎来到待货区"},
                {"start": 3.0, "end": 6.0, "text": "这里有很多商品"}
            ]
        }

        keywords = ["待货区"]
        matches = self.engine._find_keywords(transcript, keywords)

        self.assertEqual(len(matches), 1)
        self.assertEqual(matches[0]["keyword"], "待货区")
        self.assertEqual(matches[0]["start_time"], 0.0)
        self.assertEqual(matches[0]["end_time"], 3.0)

    def test_find_keywords_multiple_matches(self):
        """测试多个关键词查找"""
        transcript = {
            "segments": [
                {"start": 0.0, "end": 3.0, "text": "待货区有商品"},
                {"start": 3.0, "end": 6.0, "text": "展示区也有"},
                {"start": 6.0, "end": 9.0, "text": "再到待货区看看"}
            ]
        }

        keywords = ["待货区", "展示区"]
        matches = self.engine._find_keywords(transcript, keywords)

        # 应该找到3个匹配(待货区2次,展示区1次)
        self.assertEqual(len(matches), 3)

    def test_find_keywords_no_match(self):
        """测试无关键词匹配"""
        transcript = {
            "segments": [
                {"start": 0.0, "end": 3.0, "text": "这里没有关键词"}
            ]
        }

        keywords = ["待货区"]
        matches = self.engine._find_keywords(transcript, keywords)

        self.assertEqual(len(matches), 0)

    def test_find_previous_scene_change(self):
        """测试向前查找场景切换点"""
        scene_changes = [
            {"time": 5.0, "confidence": 0.9},
            {"time": 10.0, "confidence": 0.8},
            {"time": 15.0, "confidence": 0.7}
        ]

        # 从12秒向前找,应该找到10秒的切换点
        result = self.engine._find_previous_scene_change(
            time=12.0,
            scene_changes=scene_changes,
            max_distance=5.0
        )

        self.assertEqual(result, 10.0)

    def test_find_previous_scene_change_none_within_distance(self):
        """测试向前查找场景切换点,超出最大距离"""
        scene_changes = [
            {"time": 5.0, "confidence": 0.9}
        ]

        # 从12秒向前找,最大距离3秒,找不到
        result = self.engine._find_previous_scene_change(
            time=12.0,
            scene_changes=scene_changes,
            max_distance=3.0
        )

        # 应该返回time - max_distance
        self.assertEqual(result, 9.0)

    def test_find_next_scene_change(self):
        """测试向后查找场景切换点"""
        scene_changes = [
            {"time": 5.0, "confidence": 0.9},
            {"time": 10.0, "confidence": 0.8},
            {"time": 15.0, "confidence": 0.7}
        ]

        # 从8秒向后找,应该找到10秒的切换点
        result = self.engine._find_next_scene_change(
            time=8.0,
            scene_changes=scene_changes,
            max_distance=5.0
        )

        self.assertEqual(result, 10.0)

    def test_find_next_scene_change_none_within_distance(self):
        """测试向后查找场景切换点,超出最大距离"""
        scene_changes = [
            {"time": 15.0, "confidence": 0.9}
        ]

        # 从8秒向后找,最大距离3秒,找不到
        result = self.engine._find_next_scene_change(
            time=8.0,
            scene_changes=scene_changes,
            max_distance=3.0
        )

        # 应该返回time + max_distance
        self.assertEqual(result, 11.0)

    def test_merge_overlapping_segments_no_overlap(self):
        """测试合并不重叠的片段"""
        segments = [
            TimeSegment(0.0, 10.0),
            TimeSegment(15.0, 25.0),
            TimeSegment(30.0, 40.0)
        ]

        merged = self.engine._merge_overlapping_segments(segments)

        # 无重叠,应该保持3个片段
        self.assertEqual(len(merged), 3)

    def test_merge_overlapping_segments_with_overlap(self):
        """测试合并重叠的片段"""
        segments = [
            TimeSegment(0.0, 10.0),
            TimeSegment(8.0, 15.0),  # 与第一个重叠
            TimeSegment(20.0, 30.0)
        ]

        merged = self.engine._merge_overlapping_segments(segments)

        # 前两个应该合并,剩下2个片段
        self.assertEqual(len(merged), 2)
        self.assertEqual(merged[0].start, 0.0)
        self.assertEqual(merged[0].end, 15.0)  # 合并后的终点
        self.assertEqual(merged[1].start, 20.0)

    def test_merge_overlapping_segments_all_overlap(self):
        """测试合并全部重叠的片段"""
        segments = [
            TimeSegment(0.0, 10.0),
            TimeSegment(5.0, 15.0),
            TimeSegment(10.0, 20.0)
        ]

        merged = self.engine._merge_overlapping_segments(segments)

        # 全部重叠,应该合并为1个片段
        self.assertEqual(len(merged), 1)
        self.assertEqual(merged[0].start, 0.0)
        self.assertEqual(merged[0].end, 20.0)

    def test_merge_overlapping_segments_empty_list(self):
        """测试合并空列表"""
        segments = []
        merged = self.engine._merge_overlapping_segments(segments)
        self.assertEqual(len(merged), 0)

    def test_generate_edit_plan_with_keywords(self):
        """测试生成剪辑方案(有关键词)"""
        transcript = {
            "segments": [
                {"start": 0.0, "end": 3.0, "text": "欢迎"},
                {"start": 3.0, "end": 6.0, "text": "待货区"},
                {"start": 6.0, "end": 9.0, "text": "商品"}
            ]
        }

        scene_analysis = {
            "duration": 10.0,
            "scene_changes": [
                {"time": 2.0, "confidence": 0.9},
                {"time": 7.0, "confidence": 0.8}
            ]
        }

        keywords = ["待货区"]

        plan = self.engine.generate_edit_plan(transcript, scene_analysis, keywords)

        # 应该生成剪辑方案
        self.assertIsInstance(plan, EditPlan)
        self.assertGreater(len(plan.segments), 0)
        self.assertIn("待货区", plan.reason)

    def test_generate_edit_plan_no_keywords(self):
        """测试生成剪辑方案(无关键词)"""
        transcript = {
            "segments": [
                {"start": 0.0, "end": 5.0, "text": "这里没有关键词"}
            ]
        }

        scene_analysis = {
            "duration": 10.0,
            "scene_changes": []
        }

        keywords = ["待货区"]

        plan = self.engine.generate_edit_plan(transcript, scene_analysis, keywords)

        # 无关键词,应该返回完整视频
        self.assertIsInstance(plan, EditPlan)
        self.assertEqual(len(plan.segments), 1)
        self.assertEqual(plan.segments[0].start, 0.0)
        self.assertEqual(plan.segments[0].end, 10.0)
        self.assertIn("未检测到", plan.reason)

    def test_generate_edit_plan_with_scene_boundary_alignment(self):
        """测试剪辑方案场景边界对齐"""
        transcript = {
            "segments": [
                {"start": 0.0, "end": 5.0, "text": "前面内容"},
                {"start": 5.0, "end": 10.0, "text": "待货区关键词"},
                {"start": 10.0, "end": 15.0, "text": "后面内容"}
            ]
        }

        scene_analysis = {
            "duration": 20.0,
            "scene_changes": [
                {"time": 4.0, "confidence": 0.9},   # 关键词前的场景切换
                {"time": 12.0, "confidence": 0.8}   # 关键词后的场景切换
            ]
        }

        keywords = ["待货区"]

        plan = self.engine.generate_edit_plan(transcript, scene_analysis, keywords)

        # 片段边界应该对齐到场景切换点
        self.assertEqual(len(plan.segments), 1)
        segment = plan.segments[0]

        # 起点应该向前对齐到4秒的场景切换点
        self.assertEqual(segment.start, 4.0)
        # 终点应该向后对齐到12秒的场景切换点
        self.assertEqual(segment.end, 12.0)

    def test_generate_edit_plan_multiple_keywords_merge(self):
        """测试多个关键词片段合并"""
        transcript = {
            "segments": [
                {"start": 0.0, "end": 3.0, "text": "待货区1"},
                {"start": 3.0, "end": 6.0, "text": "中间内容"},
                {"start": 6.0, "end": 9.0, "text": "待货区2"}
            ]
        }

        scene_analysis = {
            "duration": 12.0,
            "scene_changes": []
        }

        keywords = ["待货区"]

        plan = self.engine.generate_edit_plan(transcript, scene_analysis, keywords)

        # 两个接近的关键词片段应该合并
        # (具体行为取决于max_distance参数)
        self.assertIsInstance(plan, EditPlan)
        self.assertGreater(len(plan.segments), 0)


if __name__ == "__main__":
    unittest.main()
