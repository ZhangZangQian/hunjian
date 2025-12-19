"""
Whisper语音识别引擎
支持模型动态切换、GPU加速和CPU降级
"""

import time
from typing import List, Dict, Optional, Callable
from pathlib import Path

from utils.logger import get_logger
from data.models import TranscriptResult


logger = get_logger("WhisperASR")


class WhisperASR:
    """基于Whisper的语音识别引擎"""

    def __init__(self, model_size: str = "base", device: str = "auto"):
        """
        初始化Whisper模型

        Args:
            model_size: 模型大小 (tiny/base/small/medium)
            device: 设备类型 (auto/cuda/cpu)
        """
        self.model_size = model_size
        self.device = self._determine_device(device)
        self.model = None

        logger.info(f"初始化Whisper模型: {model_size}, 设备: {self.device}")

    def _determine_device(self, device: str) -> str:
        """确定实际使用的设备"""
        if device == "auto":
            try:
                import torch
                if torch.cuda.is_available():
                    logger.info("检测到CUDA可用,使用GPU加速")
                    return "cuda"
            except ImportError:
                pass

            logger.info("CUDA不可用,使用CPU模式")
            return "cpu"

        return device

    def load_model(self):
        """加载Whisper模型"""
        if self.model is not None:
            logger.debug("模型已加载,跳过")
            return

        try:
            import whisper

            start_time = time.time()
            logger.info(f"开始加载Whisper {self.model_size}模型...")

            self.model = whisper.load_model(
                self.model_size,
                device=self.device
            )

            duration = time.time() - start_time
            logger.info(f"模型加载完成,用时: {duration:.1f}秒")

        except Exception as e:
            logger.error(f"模型加载失败: {e}")

            # 如果GPU加载失败,尝试CPU
            if self.device == "cuda":
                logger.warning("GPU加载失败,尝试切换到CPU模式")
                self.device = "cpu"
                try:
                    import whisper
                    self.model = whisper.load_model(self.model_size, device="cpu")
                    logger.info("CPU模式加载成功")
                except Exception as cpu_error:
                    raise RuntimeError(f"模型加载完全失败: {cpu_error}")
            else:
                raise RuntimeError(f"模型加载失败: {e}")

    def transcribe(
        self,
        audio_path: str,
        language: str = "zh",
        progress_callback: Optional[Callable[[int], None]] = None
    ) -> TranscriptResult:
        """
        语音转文字

        Args:
            audio_path: 音频文件路径
            language: 语言代码
            progress_callback: 进度回调

        Returns:
            TranscriptResult: 转录结果

        Raises:
            RuntimeError: 转录失败
        """
        # 确保模型已加载
        if self.model is None:
            self.load_model()

        start_time = time.time()
        logger.info(f"开始语音识别: {audio_path}")

        try:
            # 执行转录
            result = self.model.transcribe(
                audio_path,
                language=language,
                task="transcribe",
                verbose=False
            )

            # 格式化结果
            transcript_result = TranscriptResult(
                text=result["text"],
                segments=[
                    {
                        "start": seg["start"],
                        "end": seg["end"],
                        "text": seg["text"].strip()
                    }
                    for seg in result["segments"]
                ],
                language=result.get("language", language)
            )

            duration = time.time() - start_time
            logger.info(
                f"语音识别完成: 识别文本长度={len(transcript_result.text)}, "
                f"片段数={len(transcript_result.segments)}, "
                f"用时={duration:.1f}秒"
            )

            if progress_callback:
                progress_callback(100)

            return transcript_result

        except Exception as e:
            logger.error(f"语音识别失败: {e}")
            raise RuntimeError(f"语音识别失败: {str(e)}")

    def detect_keywords(
        self,
        transcript: TranscriptResult,
        keywords: List[str]
    ) -> List[Dict]:
        """
        检测关键词出现位置

        Args:
            transcript: 转录结果
            keywords: 关键词列表

        Returns:
            匹配结果列表
        """
        matches = []

        for segment in transcript.segments:
            segment_text = segment["text"]

            for keyword in keywords:
                if keyword in segment_text:
                    match = {
                        "keyword": keyword,
                        "start_time": segment["start"],
                        "end_time": segment["end"],
                        "context": segment_text,
                        "confidence": 1.0  # 精确匹配
                    }
                    matches.append(match)
                    logger.debug(f"检测到关键词 '{keyword}' at {segment['start']:.1f}s")

        logger.info(f"关键词检测完成: 找到 {len(matches)} 处匹配")
        return matches


class WhisperModelCache:
    """Whisper模型缓存管理"""

    _model_cache = {}

    @classmethod
    def get_model(cls, model_size: str, device: str = "auto") -> WhisperASR:
        """获取缓存的模型"""
        cache_key = f"{model_size}_{device}"

        if cache_key not in cls._model_cache:
            logger.info(f"创建新的Whisper模型实例: {cache_key}")
            asr = WhisperASR(model_size, device)
            asr.load_model()
            cls._model_cache[cache_key] = asr
        else:
            logger.debug(f"使用缓存的模型: {cache_key}")

        return cls._model_cache[cache_key]

    @classmethod
    def clear_cache(cls):
        """清理模型缓存"""
        logger.info("清理Whisper模型缓存")
        cls._model_cache.clear()

        # 触发垃圾回收
        import gc
        gc.collect()

        # 如果使用CUDA,清理显存
        try:
            import torch
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
                logger.info("CUDA缓存已清理")
        except ImportError:
            pass


if __name__ == "__main__":
    # 测试Whisper识别
    asr = WhisperASR(model_size="base", device="auto")

    test_audio = "test_audio.wav"
    if Path(test_audio).exists():
        result = asr.transcribe(test_audio, language="zh")
        print(f"识别文本: {result.text}")
        print(f"片段数: {len(result.segments)}")

        # 测试关键词检测
        keywords = ["待货区", "待货"]
        matches = asr.detect_keywords(result, keywords)
        print(f"关键词匹配: {len(matches)}处")
        for match in matches:
            print(f"  - {match['keyword']} at {match['start_time']:.1f}s: {match['context']}")
