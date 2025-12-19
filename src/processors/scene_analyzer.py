"""
视频场景分析引擎
检测场景切换、人脸出现和亮度变化
"""

import cv2
import numpy as np
from typing import List, Dict, Optional
import time

from utils.logger import get_logger
from data.models import SceneAnalysis


logger = get_logger("SceneAnalyzer")

# 场景切换阈值
SCENE_CHANGE_THRESHOLD = 30.0


class SceneAnalyzer:
    """视频场景分析引擎"""

    def __init__(self):
        self.face_cascade = None
        try:
            # 加载人脸检测分类器
            cascade_path = cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
            self.face_cascade = cv2.CascadeClassifier(cascade_path)
            logger.info("人脸检测分类器加载成功")
        except Exception as e:
            logger.warning(f"人脸检测分类器加载失败: {e}")

    def analyze_video(
        self,
        video_path: str,
        sample_interval: int = 5
    ) -> SceneAnalysis:
        """
        全面分析视频内容

        Args:
            video_path: 视频文件路径
            sample_interval: 采样间隔(帧)

        Returns:
            SceneAnalysis: 场景分析结果
        """
        start_time = time.time()
        logger.info(f"开始场景分析: {video_path}")

        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            raise RuntimeError(f"无法打开视频: {video_path}")

        fps = cap.get(cv2.CAP_PROP_FPS)
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        duration = total_frames / fps if fps > 0 else 0

        logger.info(f"视频信息: FPS={fps}, 总帧数={total_frames}, 时长={duration:.1f}s")

        scene_changes = []
        face_appearances = []
        brightness_curve = []

        frame_idx = 0
        prev_frame = None

        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                break

            # 采样策略:每sample_interval帧处理一次
            if frame_idx % sample_interval != 0:
                frame_idx += 1
                continue

            timestamp = frame_idx / fps if fps > 0 else 0

            # 1. 检测场景切换
            if prev_frame is not None:
                diff = cv2.absdiff(prev_frame, frame)
                diff_score = np.mean(diff)

                if diff_score > SCENE_CHANGE_THRESHOLD:
                    scene_changes.append({
                        "time": timestamp,
                        "frame": frame_idx,
                        "confidence": float(diff_score)
                    })

            # 2. 检测人脸
            if self.face_cascade is not None:
                gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                faces = self.face_cascade.detectMultiScale(
                    gray,
                    scaleFactor=1.1,
                    minNeighbors=4,
                    minSize=(30, 30)
                )

                if len(faces) > 0:
                    face_appearances.append({
                        "time": timestamp,
                        "count": len(faces),
                        "positions": faces.tolist()
                    })

            # 3. 分析亮度
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            brightness = float(np.mean(gray))
            brightness_curve.append({
                "time": timestamp,
                "value": brightness
            })

            prev_frame = frame.copy()
            frame_idx += 1

            # 进度日志
            if frame_idx % (total_frames // 10 + 1) == 0:
                progress = (frame_idx / total_frames) * 100
                logger.debug(f"场景分析进度: {progress:.0f}%")

        cap.release()

        analysis_duration = time.time() - start_time
        logger.info(
            f"场景分析完成: 用时={analysis_duration:.1f}s, "
            f"场景切换={len(scene_changes)}, 人脸出现={len(face_appearances)}"
        )

        return SceneAnalysis(
            duration=duration,
            fps=fps,
            scene_changes=scene_changes,
            face_appearances=face_appearances,
            brightness_curve=brightness_curve
        )

    def find_nearest_scene_change(
        self,
        target_time: float,
        scene_changes: List[Dict],
        direction: str = "before",
        max_distance: float = 5.0
    ) -> Optional[float]:
        """
        查找最近的场景切换点

        Args:
            target_time: 目标时间
            scene_changes: 场景切换列表
            direction: 方向 ("before"/"after")
            max_distance: 最大距离(秒)

        Returns:
            场景切换时间,如果未找到则返回None
        """
        if direction == "before":
            candidates = [
                sc for sc in scene_changes
                if sc["time"] < target_time and (target_time - sc["time"]) <= max_distance
            ]
            if candidates:
                return max(candidates, key=lambda x: x["time"])["time"]
        else:  # after
            candidates = [
                sc for sc in scene_changes
                if sc["time"] > target_time and (sc["time"] - target_time) <= max_distance
            ]
            if candidates:
                return min(candidates, key=lambda x: x["time"])["time"]

        return None


if __name__ == "__main__":
    analyzer = SceneAnalyzer()

    test_video = "test_video.mp4"
    import os
    if os.path.exists(test_video):
        result = analyzer.analyze_video(test_video)
        print(f"视频时长: {result.duration:.1f}s")
        print(f"场景切换: {len(result.scene_changes)}处")
        print(f"人脸出现: {len(result.face_appearances)}次")
        print(f"亮度数据点: {len(result.brightness_curve)}个")
