"""
视频编辑器
视频切割、合并和GPU编码支持
"""

import subprocess
import os
from pathlib import Path
from typing import List, Optional
import time

from utils.logger import get_logger
from data.models import TimeSegment


logger = get_logger("VideoEditor")


class VideoEditor:
    """基于FFmpeg的视频编辑引擎"""

    def __init__(
        self,
        ffmpeg_path: str = "ffmpeg",
        temp_dir: str = "temp",
        use_gpu: bool = True
    ):
        self.ffmpeg_path = ffmpeg_path
        self.temp_dir = Path(temp_dir)
        self.temp_dir.mkdir(parents=True, exist_ok=True)
        self.use_gpu = use_gpu and self._check_gpu()

        if self.use_gpu:
            logger.info("GPU编码已启用 (h264_nvenc)")
        else:
            logger.info("使用CPU编码 (libx264)")

    def _check_gpu(self) -> bool:
        """检测GPU编码是否可用"""
        try:
            result = subprocess.run(
                [self.ffmpeg_path, "-encoders"],
                capture_output=True,
                text=True,
                timeout=5
            )
            return "h264_nvenc" in result.stdout
        except:
            return False

    def create_clips(
        self,
        video_path: str,
        segments: List[TimeSegment],
        output_dir: Optional[str] = None
    ) -> List[str]:
        """
        根据时间段列表创建视频片段

        Args:
            video_path: 输入视频路径
            segments: 时间段列表
            output_dir: 输出目录

        Returns:
            片段文件路径列表
        """
        if output_dir is None:
            output_dir = self.temp_dir / "clips"

        Path(output_dir).mkdir(parents=True, exist_ok=True)

        logger.info(f"开始切割视频: {len(segments)} 个片段")

        clips = []
        for i, segment in enumerate(segments):
            output_path = Path(output_dir) / f"clip_{i:03d}.mp4"

            start_time = time.time()

            cmd = [
                self.ffmpeg_path,
                "-i", video_path,
                "-ss", str(segment.start),
                "-to", str(segment.end),
            ]

            # 选择编码器
            if self.use_gpu:
                cmd.extend([
                    "-c:v", "h264_nvenc",
                    "-preset", "p4",
                    "-rc", "vbr",
                    "-cq", "23",
                    "-b:v", "0"
                ])
            else:
                cmd.extend([
                    "-c:v", "libx264",
                    "-preset", "medium",
                    "-crf", "23"
                ])

            cmd.extend([
                "-c:a", "aac",
                "-b:a", "128k",
                "-y",
                str(output_path)
            ])

            try:
                subprocess.run(
                    cmd,
                    check=True,
                    capture_output=True,
                    timeout=300
                )

                duration = time.time() - start_time
                clips.append(str(output_path))

                logger.debug(
                    f"片段 {i+1}/{len(segments)} 完成: "
                    f"{segment.start:.1f}s-{segment.end:.1f}s, "
                    f"用时={duration:.1f}s"
                )

            except subprocess.TimeoutExpired:
                logger.error(f"片段 {i} 处理超时")
                raise
            except subprocess.CalledProcessError as e:
                logger.error(f"片段 {i} 处理失败: {e.stderr}")
                raise

        logger.info(f"视频切割完成: {len(clips)} 个片段")
        return clips

    def concatenate_clips(
        self,
        clips: List[str],
        output_path: str
    ) -> str:
        """
        合并多个视频片段

        Args:
            clips: 片段文件路径列表
            output_path: 输出文件路径

        Returns:
            输出文件路径
        """
        logger.info(f"开始合并视频: {len(clips)} 个片段 -> {output_path}")

        # 创建concat文件列表
        concat_file = self.temp_dir / "concat_list.txt"
        with open(concat_file, "w", encoding='utf-8') as f:
            for clip in clips:
                # 使用绝对路径避免路径问题
                abs_path = os.path.abspath(clip)
                f.write(f"file '{abs_path}'\n")

        start_time = time.time()

        cmd = [
            self.ffmpeg_path,
            "-f", "concat",
            "-safe", "0",
            "-i", str(concat_file),
            "-c", "copy",  # 直接复制,不重新编码
            "-y",
            output_path
        ]

        try:
            subprocess.run(
                cmd,
                check=True,
                capture_output=True,
                timeout=600
            )

            duration = time.time() - start_time
            file_size = os.path.getsize(output_path) / 1024 / 1024

            logger.info(
                f"视频合并完成: {output_path}, "
                f"大小={file_size:.1f}MB, 用时={duration:.1f}s"
            )

            return output_path

        except Exception as e:
            logger.error(f"视频合并失败: {e}")
            raise

    def add_subtitle(
        self,
        video_path: str,
        srt_path: str,
        output_path: str
    ) -> str:
        """添加字幕到视频"""
        logger.info(f"添加字幕: {srt_path} -> {output_path}")

        cmd = [
            self.ffmpeg_path,
            "-i", video_path,
            "-vf", f"subtitles={srt_path}",
            "-c:a", "copy",
            "-y",
            output_path
        ]

        try:
            subprocess.run(
                cmd,
                check=True,
                capture_output=True,
                timeout=600
            )

            logger.info("字幕添加完成")
            return output_path

        except Exception as e:
            logger.error(f"字幕添加失败: {e}")
            raise


if __name__ == "__main__":
    editor = VideoEditor()

    test_video = "test_video.mp4"
    if os.path.exists(test_video):
        # 测试切割
        segments = [
            TimeSegment(0, 10),
            TimeSegment(20, 30),
        ]

        clips = editor.create_clips(test_video, segments)
        print(f"创建片段: {clips}")

        # 测试合并
        output = "output_merged.mp4"
        result = editor.concatenate_clips(clips, output)
        print(f"合并完成: {result}")
