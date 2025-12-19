"""
剪辑逻辑引擎
根据关键词和场景分析生成智能剪辑方案
"""

from typing import List, Optional
from data.models import TranscriptResult, SceneAnalysis, EditPlan, TimeSegment
from utils.logger import get_logger


logger = get_logger("EditLogicEngine")


class EditLogicEngine:
    """智能剪辑逻辑引擎"""

    def __init__(self, max_distance: float = 5.0):
        """
        Args:
            max_distance: 场景边界搜索最大距离(秒)
        """
        self.max_distance = max_distance

    def generate_edit_plan(
        self,
        transcript: TranscriptResult,
        scene_analysis: SceneAnalysis,
        keywords: List[str]
    ) -> EditPlan:
        """
        生成剪辑方案

        核心逻辑:
        1. 检测关键词位置
        2. 找到最近的场景切换点
        3. 确定保留片段的起止点
        4. 合并重叠片段

        Args:
            transcript: 转录结果
            scene_analysis: 场景分析结果
            keywords: 关键词列表

        Returns:
            EditPlan: 剪辑方案
        """
        logger.info("开始生成剪辑方案")

        # 1. 查找所有关键词位置
        keyword_matches = self._find_keywords(transcript, keywords)

        if not keyword_matches:
            logger.warning("未检测到关键词,返回完整视频")
            return EditPlan(
                segments=[TimeSegment(0, scene_analysis.duration)],
                keyword_matches=[],
                reason="未检测到待货区关键词,保留完整视频"
            )

        logger.info(f"检测到 {len(keyword_matches)} 个关键词匹配")

        # 2. 对于每个关键词,找到边界
        segments = []
        for match in keyword_matches:
            # 向前找最近的场景切换点
            start_time = self._find_previous_scene_change(
                match["start_time"],
                scene_analysis.scene_changes,
                self.max_distance
            )

            # 向后找最近的场景切换点
            end_time = self._find_next_scene_change(
                match["end_time"],
                scene_analysis.scene_changes,
                self.max_distance
            )

            segment = TimeSegment(start_time, end_time)
            segments.append(segment)

            logger.debug(
                f"关键词 '{match['keyword']}' at {match['start_time']:.1f}s "
                f"-> 片段 {start_time:.1f}s-{end_time:.1f}s"
            )

        # 3. 合并重叠片段
        merged_segments = self._merge_overlapping_segments(segments)

        total_duration = sum(seg.duration for seg in merged_segments)
        logger.info(
            f"剪辑方案生成完成: {len(merged_segments)} 个片段, "
            f"总时长 {total_duration:.1f}s"
        )

        return EditPlan(
            segments=merged_segments,
            keyword_matches=keyword_matches,
            reason=f"检测到{len(keyword_matches)}个待货区片段,保留相关内容"
        )

    def _find_keywords(
        self,
        transcript: TranscriptResult,
        keywords: List[str]
    ) -> List[dict]:
        """查找关键词"""
        matches = []

        for segment in transcript.segments:
            segment_text = segment["text"]

            for keyword in keywords:
                if keyword in segment_text:
                    matches.append({
                        "keyword": keyword,
                        "start_time": segment["start"],
                        "end_time": segment["end"],
                        "context": segment_text
                    })

        return matches

    def _find_previous_scene_change(
        self,
        time: float,
        scene_changes: List[dict],
        max_distance: float
    ) -> float:
        """向前查找最近的场景切换点"""
        candidates = [
            sc["time"] for sc in scene_changes
            if sc["time"] < time and (time - sc["time"]) <= max_distance
        ]

        if candidates:
            return max(candidates)

        # 如果没有找到,回退max_distance秒
        return max(0, time - max_distance)

    def _find_next_scene_change(
        self,
        time: float,
        scene_changes: List[dict],
        max_distance: float
    ) -> float:
        """向后查找最近的场景切换点"""
        candidates = [
            sc["time"] for sc in scene_changes
            if sc["time"] > time and (sc["time"] - time) <= max_distance
        ]

        if candidates:
            return min(candidates)

        # 如果没有找到,前进max_distance秒
        return time + max_distance

    def _merge_overlapping_segments(
        self,
        segments: List[TimeSegment]
    ) -> List[TimeSegment]:
        """合并重叠的时间段"""
        if not segments:
            return []

        # 按起始时间排序
        sorted_segments = sorted(segments, key=lambda s: s.start)
        merged = [sorted_segments[0]]

        for current in sorted_segments[1:]:
            last = merged[-1]

            # 检查是否重叠或相邻
            if current.start <= last.end + 1.0:  # 允许1秒间隙
                # 合并
                last.end = max(last.end, current.end)
                logger.debug(f"合并片段: 新边界 {last.start:.1f}s-{last.end:.1f}s")
            else:
                # 无重叠,添加新片段
                merged.append(current)

        return merged


if __name__ == "__main__":
    # 测试剪辑逻辑
    from data.models import TranscriptResult, SceneAnalysis

    # 模拟转录结果
    transcript = TranscriptResult(
        text="欢迎来到待货区,这里有很多商品",
        segments=[
            {"start": 0.0, "end": 3.0, "text": "欢迎来到待货区"},
            {"start": 3.0, "end": 6.0, "text": "这里有很多商品"},
        ],
        language="zh"
    )

    # 模拟场景分析
    scene_analysis = SceneAnalysis(
        duration=10.0,
        fps=30.0,
        scene_changes=[
            {"time": 2.0, "frame": 60, "confidence": 50.0},
            {"time": 5.0, "frame": 150, "confidence": 60.0},
        ],
        face_appearances=[],
        brightness_curve=[]
    )

    engine = EditLogicEngine()
    plan = engine.generate_edit_plan(transcript, scene_analysis, ["待货区"])

    print(f"剪辑方案: {len(plan.segments)} 个片段")
    for seg in plan.segments:
        print(f"  - {seg.start:.1f}s - {seg.end:.1f}s (时长: {seg.duration:.1f}s)")
