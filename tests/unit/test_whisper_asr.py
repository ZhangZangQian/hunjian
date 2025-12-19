"""
Whisper ASR 语音识别引擎测试
"""

import unittest
from unittest.mock import Mock, patch, MagicMock
import sys
import os

# 添加src目录到Python路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'src'))

from processors.whisper_asr import WhisperASR


class TestWhisperASR(unittest.TestCase):
    """Whisper ASR测试"""

    def setUp(self):
        """测试前准备"""
        self.model_size = "base"

    @patch('processors.whisper_asr.whisper')
    def test_init_with_default_model(self, mock_whisper):
        """测试默认模型初始化"""
        mock_model = Mock()
        mock_whisper.load_model.return_value = mock_model

        asr = WhisperASR()

        mock_whisper.load_model.assert_called_once_with("base")
        self.assertEqual(asr.model_size, "base")
        self.assertEqual(asr.model, mock_model)

    @patch('processors.whisper_asr.whisper')
    def test_init_with_custom_model(self, mock_whisper):
        """测试自定义模型初始化"""
        mock_model = Mock()
        mock_whisper.load_model.return_value = mock_model

        asr = WhisperASR(model_size="small")

        mock_whisper.load_model.assert_called_once_with("small")
        self.assertEqual(asr.model_size, "small")

    @patch('processors.whisper_asr.whisper')
    def test_init_with_device_auto(self, mock_whisper):
        """测试设备自动选择"""
        mock_model = Mock()
        mock_whisper.load_model.return_value = mock_model

        asr = WhisperASR(device="auto")

        # 应该调用load_model,设备由whisper自动选择
        mock_whisper.load_model.assert_called_once()

    @patch('processors.whisper_asr.torch')
    @patch('processors.whisper_asr.whisper')
    def test_init_with_cuda_available(self, mock_whisper, mock_torch):
        """测试CUDA可用时的初始化"""
        mock_torch.cuda.is_available.return_value = True
        mock_model = Mock()
        mock_whisper.load_model.return_value = mock_model

        asr = WhisperASR(device="cuda")

        self.assertEqual(asr.device, "cuda")

    @patch('processors.whisper_asr.torch')
    @patch('processors.whisper_asr.whisper')
    def test_init_with_cuda_unavailable(self, mock_whisper, mock_torch):
        """测试CUDA不可用时自动降级到CPU"""
        mock_torch.cuda.is_available.return_value = False
        mock_model = Mock()
        mock_whisper.load_model.return_value = mock_model

        asr = WhisperASR(device="cuda")

        # 应该降级到CPU
        self.assertEqual(asr.device, "cpu")

    @patch('processors.whisper_asr.whisper')
    def test_transcribe_success(self, mock_whisper):
        """测试转录成功"""
        mock_model = Mock()
        mock_whisper.load_model.return_value = mock_model

        # 模拟Whisper返回结果
        mock_result = {
            "text": "这是测试文本",
            "segments": [
                {
                    "start": 0.0,
                    "end": 2.5,
                    "text": "这是"
                },
                {
                    "start": 2.5,
                    "end": 5.0,
                    "text": "测试文本"
                }
            ],
            "language": "zh"
        }
        mock_model.transcribe.return_value = mock_result

        asr = WhisperASR()
        result = asr.transcribe("test_audio.wav")

        # 验证调用参数
        mock_model.transcribe.assert_called_once_with(
            "test_audio.wav",
            language="zh",
            task="transcribe",
            verbose=False
        )

        # 验证返回结果
        self.assertEqual(result["text"], "这是测试文本")
        self.assertEqual(len(result["segments"]), 2)
        self.assertEqual(result["language"], "zh")

    @patch('processors.whisper_asr.whisper')
    def test_transcribe_with_progress_callback(self, mock_whisper):
        """测试带进度回调的转录"""
        mock_model = Mock()
        mock_whisper.load_model.return_value = mock_model

        mock_result = {
            "text": "测试",
            "segments": [{"start": 0.0, "end": 1.0, "text": "测试"}],
            "language": "zh"
        }
        mock_model.transcribe.return_value = mock_result

        asr = WhisperASR()
        progress_callback = Mock()

        result = asr.transcribe("test_audio.wav", progress_callback=progress_callback)

        # 验证进度回调被调用
        self.assertTrue(progress_callback.called)
        self.assertEqual(result["text"], "测试")

    @patch('processors.whisper_asr.whisper')
    def test_detect_keywords_exact_match(self, mock_whisper):
        """测试精确关键词匹配"""
        mock_model = Mock()
        mock_whisper.load_model.return_value = mock_model

        asr = WhisperASR()

        transcript = {
            "text": "欢迎来到待货区查看商品",
            "segments": [
                {"start": 0.0, "end": 3.0, "text": "欢迎来到待货区"},
                {"start": 3.0, "end": 6.0, "text": "查看商品"}
            ]
        }

        keywords = ["待货区"]
        matches = asr.detect_keywords(transcript, keywords)

        self.assertEqual(len(matches), 1)
        self.assertEqual(matches[0]["keyword"], "待货区")
        self.assertEqual(matches[0]["start_time"], 0.0)
        self.assertEqual(matches[0]["end_time"], 3.0)
        self.assertIn("待货区", matches[0]["context"])

    @patch('processors.whisper_asr.whisper')
    def test_detect_keywords_multiple_matches(self, mock_whisper):
        """测试多个关键词匹配"""
        mock_model = Mock()
        mock_whisper.load_model.return_value = mock_model

        asr = WhisperASR()

        transcript = {
            "text": "待货区有很多商品,请到待货区查看",
            "segments": [
                {"start": 0.0, "end": 3.0, "text": "待货区有很多商品"},
                {"start": 3.0, "end": 6.0, "text": "请到待货区查看"}
            ]
        }

        keywords = ["待货区"]
        matches = asr.detect_keywords(transcript, keywords)

        # 应该找到2个匹配
        self.assertEqual(len(matches), 2)

    @patch('processors.whisper_asr.whisper')
    def test_detect_keywords_no_match(self, mock_whisper):
        """测试无关键词匹配"""
        mock_model = Mock()
        mock_whisper.load_model.return_value = mock_model

        asr = WhisperASR()

        transcript = {
            "text": "这里没有目标关键词",
            "segments": [
                {"start": 0.0, "end": 3.0, "text": "这里没有目标关键词"}
            ]
        }

        keywords = ["待货区"]
        matches = asr.detect_keywords(transcript, keywords)

        self.assertEqual(len(matches), 0)

    @patch('processors.whisper_asr.whisper')
    def test_detect_keywords_multiple_keywords(self, mock_whisper):
        """测试多个关键词"""
        mock_model = Mock()
        mock_whisper.load_model.return_value = mock_model

        asr = WhisperASR()

        transcript = {
            "text": "待货区和展示区都有商品",
            "segments": [
                {"start": 0.0, "end": 5.0, "text": "待货区和展示区都有商品"}
            ]
        }

        keywords = ["待货区", "展示区"]
        matches = asr.detect_keywords(transcript, keywords)

        # 应该找到2个不同的关键词
        self.assertEqual(len(matches), 2)
        matched_keywords = [m["keyword"] for m in matches]
        self.assertIn("待货区", matched_keywords)
        self.assertIn("展示区", matched_keywords)

    @patch('processors.whisper_asr.whisper')
    def test_get_model_info(self, mock_whisper):
        """测试获取模型信息"""
        mock_model = Mock()
        mock_whisper.load_model.return_value = mock_model

        asr = WhisperASR(model_size="base")
        info = asr.get_model_info()

        self.assertEqual(info["model_size"], "base")
        self.assertIn("device", info)
        self.assertIn("model_loaded", info)

    @patch('processors.whisper_asr.whisper')
    def test_transcribe_file_not_found(self, mock_whisper):
        """测试音频文件不存在"""
        mock_model = Mock()
        mock_model.transcribe.side_effect = FileNotFoundError("文件不存在")
        mock_whisper.load_model.return_value = mock_model

        asr = WhisperASR()

        with self.assertRaises(FileNotFoundError):
            asr.transcribe("nonexistent.wav")

    @patch('processors.whisper_asr.whisper')
    def test_transcribe_with_language_option(self, mock_whisper):
        """测试指定语言选项"""
        mock_model = Mock()
        mock_whisper.load_model.return_value = mock_model

        mock_result = {
            "text": "English text",
            "segments": [{"start": 0.0, "end": 1.0, "text": "English text"}],
            "language": "en"
        }
        mock_model.transcribe.return_value = mock_result

        asr = WhisperASR()
        result = asr.transcribe("test_audio.wav", language="en")

        # 验证使用了正确的语言参数
        call_args = mock_model.transcribe.call_args
        self.assertEqual(call_args[1]["language"], "en")
        self.assertEqual(result["language"], "en")


if __name__ == "__main__":
    unittest.main()
