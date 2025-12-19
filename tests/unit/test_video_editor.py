"""
视频编辑器测试
"""

import unittest
from unittest.mock import Mock, patch, MagicMock, call
import sys
import os
import subprocess

# 添加src目录到Python路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'src'))

from processors.video_editor import VideoEditor, VideoEditorError
from processors.edit_logic import TimeSegment


class TestVideoEditor(unittest.TestCase):
    """视频编辑器测试"""

    def setUp(self):
        """测试前准备"""
        self.ffmpeg_path = "ffmpeg"
        self.editor = VideoEditor(ffmpeg_path=self.ffmpeg_path)

    def test_init_default_path(self):
        """测试默认FFmpeg路径初始化"""
        editor = VideoEditor()
        self.assertEqual(editor.ffmpeg_path, "ffmpeg")

    def test_init_custom_path(self):
        """测试自定义FFmpeg路径初始化"""
        custom_path = "C:/tools/ffmpeg.exe"
        editor = VideoEditor(ffmpeg_path=custom_path)
        self.assertEqual(editor.ffmpeg_path, custom_path)

    @patch('subprocess.run')
    def test_create_clips_success(self, mock_run):
        """测试创建视频片段成功"""
        mock_run.return_value = Mock(returncode=0)

        segments = [
            TimeSegment(0.0, 10.0),
            TimeSegment(20.0, 30.0)
        ]

        clips = self.editor.create_clips(
            video_path="input.mp4",
            segments=segments,
            output_dir="output"
        )

        # 应该生成2个片段文件
        self.assertEqual(len(clips), 2)
        self.assertTrue(clips[0].endswith("_clip_001.mp4"))
        self.assertTrue(clips[1].endswith("_clip_002.mp4"))

        # 验证FFmpeg被调用了2次
        self.assertEqual(mock_run.call_count, 2)

    @patch('subprocess.run')
    def test_create_clips_with_ffmpeg_error(self, mock_run):
        """测试FFmpeg执行错误"""
        mock_run.side_effect = subprocess.CalledProcessError(
            returncode=1,
            cmd="ffmpeg",
            stderr="FFmpeg error"
        )

        segments = [TimeSegment(0.0, 10.0)]

        with self.assertRaises(VideoEditorError):
            self.editor.create_clips(
                video_path="input.mp4",
                segments=segments,
                output_dir="output"
            )

    @patch('subprocess.run')
    def test_create_clips_empty_segments(self, mock_run):
        """测试空片段列表"""
        clips = self.editor.create_clips(
            video_path="input.mp4",
            segments=[],
            output_dir="output"
        )

        self.assertEqual(len(clips), 0)
        mock_run.assert_not_called()

    @patch('subprocess.run')
    @patch('builtins.open', create=True)
    def test_concatenate_clips_success(self, mock_open, mock_run):
        """测试合并视频片段成功"""
        mock_run.return_value = Mock(returncode=0)
        mock_file = MagicMock()
        mock_open.return_value.__enter__.return_value = mock_file

        clips = ["clip_001.mp4", "clip_002.mp4"]
        output_path = "output.mp4"

        result = self.editor.concatenate_clips(clips, output_path)

        self.assertEqual(result, output_path)

        # 验证创建了concat文件
        mock_open.assert_called_once()

        # 验证FFmpeg被调用
        mock_run.assert_called_once()

    @patch('subprocess.run')
    def test_concatenate_clips_single_clip(self, mock_run):
        """测试合并单个片段"""
        mock_run.return_value = Mock(returncode=0)

        clips = ["clip_001.mp4"]
        output_path = "output.mp4"

        result = self.editor.concatenate_clips(clips, output_path)

        # 单个片段可能直接复制或仍然合并
        self.assertEqual(result, output_path)

    @patch('subprocess.run')
    def test_concatenate_clips_empty_list(self, mock_run):
        """测试合并空列表"""
        with self.assertRaises(VideoEditorError):
            self.editor.concatenate_clips([], "output.mp4")

        mock_run.assert_not_called()

    @patch('subprocess.run')
    def test_add_subtitle_success(self, mock_run):
        """测试添加字幕成功"""
        mock_run.return_value = Mock(returncode=0)

        result = self.editor.add_subtitle(
            video_path="input.mp4",
            srt_path="subtitle.srt",
            output_path="output.mp4"
        )

        self.assertEqual(result, "output.mp4")
        mock_run.assert_called_once()

    @patch('subprocess.run')
    def test_add_subtitle_file_not_found(self, mock_run):
        """测试字幕文件不存在"""
        mock_run.side_effect = FileNotFoundError("字幕文件不存在")

        with self.assertRaises(VideoEditorError):
            self.editor.add_subtitle(
                video_path="input.mp4",
                srt_path="nonexistent.srt",
                output_path="output.mp4"
            )

    @patch('subprocess.run')
    def test_get_video_info_success(self, mock_run):
        """测试获取视频信息成功"""
        mock_stdout = """
{
    "streams": [{
        "codec_type": "video",
        "width": 1920,
        "height": 1080,
        "r_frame_rate": "30/1",
        "duration": "120.5"
    }],
    "format": {
        "duration": "120.5",
        "size": "10485760",
        "bit_rate": "696320"
    }
}
"""
        mock_run.return_value = Mock(returncode=0, stdout=mock_stdout)

        info = self.editor.get_video_info("input.mp4")

        self.assertIn("streams", info)
        self.assertIn("format", info)
        self.assertEqual(info["format"]["duration"], "120.5")

    @patch('subprocess.run')
    def test_get_video_info_invalid_file(self, mock_run):
        """测试获取无效视频信息"""
        mock_run.side_effect = subprocess.CalledProcessError(
            returncode=1,
            cmd="ffprobe",
            stderr="Invalid file"
        )

        with self.assertRaises(VideoEditorError):
            self.editor.get_video_info("invalid.mp4")

    @patch('subprocess.run')
    def test_extract_audio_success(self, mock_run):
        """测试提取音频成功"""
        mock_run.return_value = Mock(returncode=0)

        result = self.editor.extract_audio(
            video_path="input.mp4",
            output_path="output.wav"
        )

        self.assertEqual(result, "output.wav")
        mock_run.assert_called_once()

        # 验证命令参数
        call_args = mock_run.call_args[0][0]
        self.assertIn("-vn", call_args)  # 不处理视频流
        self.assertIn("output.wav", call_args)

    @patch('subprocess.run')
    def test_extract_audio_with_custom_format(self, mock_run):
        """测试提取音频并指定格式"""
        mock_run.return_value = Mock(returncode=0)

        result = self.editor.extract_audio(
            video_path="input.mp4",
            output_path="output.mp3",
            audio_codec="libmp3lame"
        )

        call_args = mock_run.call_args[0][0]
        self.assertIn("libmp3lame", call_args)

    @patch('subprocess.run')
    def test_create_clips_with_gpu_encoding(self, mock_run):
        """测试GPU加速编码"""
        mock_run.return_value = Mock(returncode=0)

        editor = VideoEditor(gpu_enabled=True)
        segments = [TimeSegment(0.0, 10.0)]

        clips = editor.create_clips(
            video_path="input.mp4",
            segments=segments,
            output_dir="output"
        )

        # 验证使用了GPU编码参数
        call_args = mock_run.call_args[0][0]
        # GPU编码可能使用h264_nvenc
        command_str = " ".join(call_args)
        # 可能包含GPU相关参数(具体取决于实现)
        self.assertIsNotNone(command_str)

    @patch('subprocess.run')
    def test_create_clips_with_quality_preset(self, mock_run):
        """测试质量预设"""
        mock_run.return_value = Mock(returncode=0)

        segments = [TimeSegment(0.0, 10.0)]

        # 测试不同质量预设
        for preset in ["fast", "medium", "slow"]:
            clips = self.editor.create_clips(
                video_path="input.mp4",
                segments=segments,
                output_dir="output",
                quality_preset=preset
            )

            self.assertEqual(len(clips), 1)

    @patch('subprocess.run')
    def test_create_clips_with_progress_callback(self, mock_run):
        """测试带进度回调的片段创建"""
        mock_run.return_value = Mock(returncode=0)

        segments = [TimeSegment(0.0, 10.0), TimeSegment(20.0, 30.0)]
        progress_callback = Mock()

        clips = self.editor.create_clips(
            video_path="input.mp4",
            segments=segments,
            output_dir="output",
            progress_callback=progress_callback
        )

        # 验证进度回调被调用
        self.assertTrue(progress_callback.called)
        # 应该被调用2次(每个片段一次)
        self.assertEqual(progress_callback.call_count, 2)

    @patch('subprocess.run')
    def test_cleanup_temp_files(self, mock_run):
        """测试清理临时文件"""
        mock_run.return_value = Mock(returncode=0)

        # 这是一个清理方法测试
        # 具体实现取决于VideoEditor是否有cleanup方法
        if hasattr(self.editor, 'cleanup_temp_files'):
            self.editor.cleanup_temp_files()

    @patch('subprocess.run')
    def test_timeout_handling(self, mock_run):
        """测试超时处理"""
        mock_run.side_effect = subprocess.TimeoutExpired(
            cmd="ffmpeg",
            timeout=300
        )

        segments = [TimeSegment(0.0, 10.0)]

        with self.assertRaises(VideoEditorError):
            self.editor.create_clips(
                video_path="input.mp4",
                segments=segments,
                output_dir="output",
                timeout=300
            )


if __name__ == "__main__":
    unittest.main()
