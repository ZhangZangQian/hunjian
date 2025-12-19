"""
FFmpeg集成与音频提取
提供安全的FFmpeg命令执行和音频提取功能
"""

import subprocess
import os
from pathlib import Path
from typing import Optional, List, Callable
import time

from utils.logger import get_logger


logger = get_logger("FFmpegExecutor")


class ProcessingError(Exception):
    """处理错误"""
    pass


class SafeFFmpegExecutor:
    """安全的FFmpeg执行器"""

    def __init__(self, ffmpeg_path: str = "ffmpeg", temp_dir: str = "temp"):
        self.ffmpeg_path = ffmpeg_path
        self.temp_dir = Path(temp_dir)
        self.temp_dir.mkdir(parents=True, exist_ok=True)

    def execute_command(
        self,
        cmd: List[str],
        timeout: int = 300,
        progress_callback: Optional[Callable[[int], None]] = None
    ) -> str:
        """
        安全执行FFmpeg命令

        Args:
            cmd: 命令列表
            timeout: 超时时间(秒)
            progress_callback: 进度回调函数

        Returns:
            命令输出

        Raises:
            ProcessingError: 处理失败
        """
        try:
            logger.info(f"执行FFmpeg命令: {' '.join(cmd[:5])}...")  # 只记录前5个参数

            result = subprocess.run(
                cmd,
                timeout=timeout,
                capture_output=True,
                text=True,
                check=True,
                shell=False,  # 不使用shell,防止命令注入
                cwd=str(self.temp_dir),  # 限制工作目录
                env=self._get_safe_env()  # 受限环境变量
            )

            logger.debug(f"FFmpeg执行成功")
            return result.stdout

        except subprocess.TimeoutExpired:
            error_msg = f"FFmpeg处理超时(>{timeout}秒)"
            logger.error(error_msg)
            raise ProcessingError(error_msg)

        except subprocess.CalledProcessError as e:
            error_msg = self._sanitize_error(e.stderr)
            logger.error(f"FFmpeg执行失败: {error_msg}")
            raise ProcessingError(f"FFmpeg错误: {error_msg}")

        except Exception as e:
            logger.error(f"未知错误: {str(e)}")
            raise ProcessingError(f"执行失败: {str(e)}")

    def _get_safe_env(self) -> dict:
        """获取受限的环境变量"""
        # 只保留必要的环境变量
        safe_env = {
            'PATH': os.environ.get('PATH', ''),
            'SYSTEMROOT': os.environ.get('SYSTEMROOT', ''),
            'TEMP': os.environ.get('TEMP', ''),
        }
        return safe_env

    def _sanitize_error(self, error_msg: str) -> str:
        """清理错误消息,移除敏感路径"""
        if not error_msg:
            return "未知错误"

        # 替换绝对路径为相对路径
        sanitized = error_msg.replace(os.path.expanduser("~"), "~")
        sanitized = sanitized.replace(str(Path.cwd()), ".")

        # 只返回最后500字符
        if len(sanitized) > 500:
            sanitized = "..." + sanitized[-500:]

        return sanitized

    def _parse_frame_rate(self, rate_str: str) -> float:
        """安全解析帧率"""
        try:
            if '/' in rate_str:
                num, den = rate_str.split('/')
                num_val = float(num)
                den_val = float(den)
                return num_val / den_val if den_val != 0 else 0.0
            return float(rate_str)
        except (ValueError, ZeroDivisionError):
            logger.warning(f"无法解析帧率: {rate_str}")
            return 0.0

    def get_video_info(self, video_path: str) -> dict:
        """获取视频信息"""
        try:
            cmd = [
                "ffprobe",
                "-v", "quiet",
                "-print_format", "json",
                "-show_format",
                "-show_streams",
                video_path
            ]

            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=30
            )

            if result.returncode != 0:
                raise ProcessingError(f"无法读取视频信息: {video_path}")

            import json
            data = json.loads(result.stdout)

            # 提取关键信息
            video_info = {
                "duration": float(data.get("format", {}).get("duration", 0)),
                "size": int(data.get("format", {}).get("size", 0)),
                "bit_rate": int(data.get("format", {}).get("bit_rate", 0)),
                "format_name": data.get("format", {}).get("format_name", ""),
            }

            # 查找视频流信息
            for stream in data.get("streams", []):
                if stream.get("codec_type") == "video":
                    video_info.update({
                        "width": stream.get("width", 0),
                        "height": stream.get("height", 0),
                        "fps": self._parse_frame_rate(stream.get("r_frame_rate", "0/1")),
                        "codec": stream.get("codec_name", ""),
                    })
                    break

            logger.info(f"视频信息: 时长={video_info['duration']:.1f}s, "
                       f"大小={video_info['size']/1024/1024:.1f}MB")

            return video_info

        except Exception as e:
            logger.error(f"获取视频信息失败: {e}")
            raise ProcessingError(f"获取视频信息失败: {str(e)}")


class AudioExtractor:
    """音频提取器"""

    def __init__(self, executor: SafeFFmpegExecutor):
        self.executor = executor
        self.logger = get_logger("AudioExtractor")

    def extract_audio(
        self,
        video_path: str,
        output_path: Optional[str] = None,
        sample_rate: int = 16000,
        channels: int = 1,
        progress_callback: Optional[Callable[[int], None]] = None
    ) -> str:
        """
        从视频中提取音频

        Args:
            video_path: 输入视频路径
            output_path: 输出音频路径(可选)
            sample_rate: 采样率(Hz)
            channels: 声道数(1=单声道,2=立体声)
            progress_callback: 进度回调

        Returns:
            输出音频文件路径

        Raises:
            ProcessingError: 提取失败
        """
        start_time = time.time()

        # 生成输出路径
        if output_path is None:
            video_name = Path(video_path).stem
            output_path = str(self.executor.temp_dir / "audio" / f"{video_name}.wav")

        Path(output_path).parent.mkdir(parents=True, exist_ok=True)

        self.logger.info(f"开始提取音频: {video_path} -> {output_path}")

        # 构建FFmpeg命令
        cmd = [
            self.executor.ffmpeg_path,
            "-i", video_path,      # 输入文件
            "-vn",                 # 不处理视频流
            "-acodec", "pcm_s16le",  # PCM 16位小端编码
            "-ar", str(sample_rate),  # 采样率
            "-ac", str(channels),     # 声道数
            "-f", "wav",           # 输出格式
            "-y",                  # 覆盖输出文件
            output_path
        ]

        try:
            # 执行提取
            self.executor.execute_command(cmd, timeout=600)

            duration = time.time() - start_time
            file_size = os.path.getsize(output_path) / 1024 / 1024  # MB

            self.logger.info(
                f"音频提取完成: {output_path}, "
                f"用时={duration:.1f}s, 大小={file_size:.1f}MB"
            )

            if progress_callback:
                progress_callback(100)

            return output_path

        except Exception as e:
            self.logger.error(f"音频提取失败: {e}")
            # 清理失败的输出文件
            if os.path.exists(output_path):
                try:
                    os.remove(output_path)
                except:
                    pass
            raise ProcessingError(f"音频提取失败: {str(e)}")

    def extract_audio_segment(
        self,
        video_path: str,
        start_time: float,
        end_time: float,
        output_path: Optional[str] = None
    ) -> str:
        """提取音频片段"""
        if output_path is None:
            video_name = Path(video_path).stem
            output_path = str(
                self.executor.temp_dir / "audio" /
                f"{video_name}_{start_time:.1f}-{end_time:.1f}.wav"
            )

        Path(output_path).parent.mkdir(parents=True, exist_ok=True)

        cmd = [
            self.executor.ffmpeg_path,
            "-i", video_path,
            "-ss", str(start_time),
            "-to", str(end_time),
            "-vn",
            "-acodec", "pcm_s16le",
            "-ar", "16000",
            "-ac", "1",
            "-f", "wav",
            "-y",
            output_path
        ]

        self.executor.execute_command(cmd, timeout=120)
        self.logger.info(f"音频片段提取完成: {start_time:.1f}s - {end_time:.1f}s")

        return output_path


if __name__ == "__main__":
    # 测试代码
    executor = SafeFFmpegExecutor()
    extractor = AudioExtractor(executor)

    # 测试视频信息获取
    test_video = "test_video.mp4"
    if os.path.exists(test_video):
        info = executor.get_video_info(test_video)
        print(f"视频信息: {info}")

        # 测试音频提取
        audio_path = extractor.extract_audio(test_video)
        print(f"音频已提取: {audio_path}")
