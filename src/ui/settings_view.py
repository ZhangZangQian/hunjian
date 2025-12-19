"""
配置管理界面
提供系统配置的可视化管理
"""

import os
import subprocess
from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QComboBox, QSpinBox, QLineEdit,
    QFormLayout, QGroupBox, QMessageBox, QFileDialog,
    QCheckBox, QTextEdit
)
from PyQt5.QtCore import Qt, pyqtSignal

from utils.logger import get_logger
from business.config_manager import ConfigManager


logger = get_logger("SettingsView")


class SettingsView(QDialog):
    """系统配置管理界面"""

    # 配置已保存信号
    config_saved = pyqtSignal(dict)

    def __init__(self, parent=None, config_manager: ConfigManager = None):
        super().__init__(parent)
        self.config_manager = config_manager or ConfigManager()
        self.setWindowTitle("系统配置")
        self.setGeometry(200, 200, 700, 600)
        self.init_ui()
        self.load_settings()
        logger.info("配置界面初始化完成")

    def init_ui(self):
        """初始化界面"""
        layout = QVBoxLayout()
        self.setLayout(layout)

        # Whisper配置组
        whisper_group = QGroupBox("Whisper 语音识别配置")
        whisper_layout = QFormLayout()
        whisper_group.setLayout(whisper_layout)

        self.model_combo = QComboBox()
        self.model_combo.addItems(["tiny", "base", "small", "medium"])
        self.model_combo.setCurrentText("base")
        whisper_layout.addRow("模型大小:", self.model_combo)

        # 模型说明
        model_info = QLabel(
            "tiny: 75MB, 快速但准确率较低\n"
            "base: 142MB, 平衡性能与准确率 (推荐)\n"
            "small: 461MB, 准确率高\n"
            "medium: 1.5GB, 准确率最高但速度慢"
        )
        model_info.setStyleSheet("font-size: 10px; color: gray;")
        whisper_layout.addRow("", model_info)

        layout.addWidget(whisper_group)

        # GPU配置组
        gpu_group = QGroupBox("GPU 加速配置")
        gpu_layout = QVBoxLayout()
        gpu_group.setLayout(gpu_layout)

        # GPU启用复选框
        gpu_enable_layout = QHBoxLayout()
        self.gpu_enabled_check = QCheckBox("启用GPU加速 (如果可用)")
        self.gpu_enabled_check.setChecked(True)
        gpu_enable_layout.addWidget(self.gpu_enabled_check)
        gpu_layout.addLayout(gpu_enable_layout)

        # GPU状态显示
        status_layout = QHBoxLayout()
        status_layout.addWidget(QLabel("GPU状态:"))
        self.gpu_status_label = QLabel("检测中...")
        self.gpu_status_label.setStyleSheet("font-weight: bold;")
        status_layout.addWidget(self.gpu_status_label)
        status_layout.addStretch()

        # GPU检测按钮
        detect_btn = QPushButton("重新检测GPU")
        detect_btn.clicked.connect(self.detect_gpu)
        status_layout.addWidget(detect_btn)
        gpu_layout.addLayout(status_layout)

        # GPU详细信息
        self.gpu_info_text = QTextEdit()
        self.gpu_info_text.setReadOnly(True)
        self.gpu_info_text.setMaximumHeight(80)
        gpu_layout.addWidget(self.gpu_info_text)

        layout.addWidget(gpu_group)

        # 性能配置组
        perf_group = QGroupBox("性能配置")
        perf_layout = QFormLayout()
        perf_group.setLayout(perf_layout)

        self.worker_spin = QSpinBox()
        self.worker_spin.setRange(1, 10)
        self.worker_spin.setValue(5)
        perf_layout.addRow("并发Worker数:", self.worker_spin)

        perf_info = QLabel("推荐值: 有GPU时5-8, 无GPU时2-3")
        perf_info.setStyleSheet("font-size: 10px; color: gray;")
        perf_layout.addRow("", perf_info)

        layout.addWidget(perf_group)

        # 路径配置组
        path_group = QGroupBox("路径配置")
        path_layout = QVBoxLayout()
        path_group.setLayout(path_layout)

        # FFmpeg路径
        ffmpeg_layout = QHBoxLayout()
        ffmpeg_layout.addWidget(QLabel("FFmpeg路径:"))
        self.ffmpeg_input = QLineEdit()
        ffmpeg_layout.addWidget(self.ffmpeg_input)
        browse_ffmpeg_btn = QPushButton("浏览")
        browse_ffmpeg_btn.clicked.connect(self.browse_ffmpeg)
        ffmpeg_layout.addWidget(browse_ffmpeg_btn)
        test_ffmpeg_btn = QPushButton("测试")
        test_ffmpeg_btn.clicked.connect(self.test_ffmpeg)
        ffmpeg_layout.addWidget(test_ffmpeg_btn)
        path_layout.addLayout(ffmpeg_layout)

        # 临时目录
        temp_layout = QHBoxLayout()
        temp_layout.addWidget(QLabel("临时目录:"))
        self.temp_input = QLineEdit("temp")
        temp_layout.addWidget(self.temp_input)
        browse_temp_btn = QPushButton("浏览")
        browse_temp_btn.clicked.connect(self.browse_temp_dir)
        temp_layout.addWidget(browse_temp_btn)
        path_layout.addLayout(temp_layout)

        # 输出目录
        output_layout = QHBoxLayout()
        output_layout.addWidget(QLabel("输出目录:"))
        self.output_input = QLineEdit("output")
        output_layout.addWidget(self.output_input)
        browse_output_btn = QPushButton("浏览")
        browse_output_btn.clicked.connect(self.browse_output_dir)
        output_layout.addWidget(browse_output_btn)
        path_layout.addLayout(output_layout)

        layout.addWidget(path_group)

        # 按钮区域
        button_layout = QHBoxLayout()

        save_btn = QPushButton("保存配置")
        save_btn.setStyleSheet("font-weight: bold;")
        save_btn.clicked.connect(self.save_settings)
        button_layout.addWidget(save_btn)

        reset_btn = QPushButton("恢复默认")
        reset_btn.clicked.connect(self.reset_to_defaults)
        button_layout.addWidget(reset_btn)

        cancel_btn = QPushButton("取消")
        cancel_btn.clicked.connect(self.reject)
        button_layout.addWidget(cancel_btn)

        layout.addLayout(button_layout)

        # 自动检测GPU
        self.detect_gpu()

    def detect_gpu(self):
        """检测GPU可用性"""
        logger.info("开始检测GPU...")
        self.gpu_status_label.setText("检测中...")
        self.gpu_status_label.setStyleSheet("font-weight: bold; color: orange;")
        self.gpu_info_text.clear()

        # 尝试检测CUDA
        try:
            result = subprocess.run(
                ["nvidia-smi", "--query-gpu=name,driver_version,memory.total",
                 "--format=csv,noheader"],
                capture_output=True,
                text=True,
                timeout=5
            )

            if result.returncode == 0 and result.stdout.strip():
                # GPU可用
                self.gpu_status_label.setText("✓ GPU 可用")
                self.gpu_status_label.setStyleSheet("font-weight: bold; color: green;")

                gpu_info = result.stdout.strip()
                self.gpu_info_text.setPlainText(f"检测到NVIDIA GPU:\n{gpu_info}")

                logger.info(f"GPU检测成功: {gpu_info}")
                QMessageBox.information(
                    self,
                    "GPU检测成功",
                    f"检测到GPU:\n{gpu_info}\n\n可以启用GPU加速以获得更好的性能!"
                )
            else:
                self._set_gpu_unavailable("nvidia-smi 未返回GPU信息")

        except FileNotFoundError:
            self._set_gpu_unavailable("未安装nvidia-smi (NVIDIA驱动)")
        except subprocess.TimeoutExpired:
            self._set_gpu_unavailable("nvidia-smi 超时")
        except Exception as e:
            self._set_gpu_unavailable(f"检测异常: {str(e)}")

    def _set_gpu_unavailable(self, reason: str):
        """设置GPU不可用状态"""
        self.gpu_status_label.setText("✗ GPU 不可用")
        self.gpu_status_label.setStyleSheet("font-weight: bold; color: red;")
        self.gpu_info_text.setPlainText(
            f"未检测到GPU: {reason}\n\n"
            "系统将自动使用CPU模式。\n"
            "如需GPU加速，请确保:\n"
            "1. 安装NVIDIA显卡\n"
            "2. 安装最新NVIDIA驱动\n"
            "3. 安装CUDA Toolkit"
        )
        logger.warning(f"GPU不可用: {reason}")

    def browse_ffmpeg(self):
        """浏览FFmpeg路径"""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "选择FFmpeg可执行文件",
            self.ffmpeg_input.text(),
            "可执行文件 (*.exe);;所有文件 (*.*)"
        )
        if file_path:
            self.ffmpeg_input.setText(file_path)

    def test_ffmpeg(self):
        """测试FFmpeg可用性"""
        ffmpeg_path = self.ffmpeg_input.text() or "ffmpeg"
        try:
            result = subprocess.run(
                [ffmpeg_path, "-version"],
                capture_output=True,
                text=True,
                timeout=5
            )

            if result.returncode == 0:
                version_line = result.stdout.split('\n')[0]
                QMessageBox.information(
                    self,
                    "FFmpeg可用",
                    f"✓ FFmpeg测试成功\n\n{version_line}"
                )
                logger.info(f"FFmpeg测试成功: {version_line}")
            else:
                QMessageBox.warning(
                    self,
                    "FFmpeg错误",
                    f"FFmpeg执行失败:\n{result.stderr}"
                )
        except FileNotFoundError:
            QMessageBox.critical(
                self,
                "FFmpeg未找到",
                f"未找到FFmpeg: {ffmpeg_path}\n\n"
                "请确保FFmpeg已安装并配置到系统PATH,\n"
                "或手动指定FFmpeg可执行文件路径"
            )
        except Exception as e:
            QMessageBox.critical(self, "测试失败", f"测试FFmpeg时出错:\n{str(e)}")

    def browse_temp_dir(self):
        """浏览临时目录"""
        dir_path = QFileDialog.getExistingDirectory(
            self,
            "选择临时目录",
            self.temp_input.text()
        )
        if dir_path:
            self.temp_input.setText(dir_path)

    def browse_output_dir(self):
        """浏览输出目录"""
        dir_path = QFileDialog.getExistingDirectory(
            self,
            "选择输出目录",
            self.output_input.text()
        )
        if dir_path:
            self.output_input.setText(dir_path)

    def validate_settings(self) -> bool:
        """验证配置有效性"""
        # 验证路径
        temp_dir = self.temp_input.text()
        output_dir = self.output_input.text()

        # 尝试创建目录
        try:
            os.makedirs(temp_dir, exist_ok=True)
            os.makedirs(output_dir, exist_ok=True)
        except Exception as e:
            QMessageBox.critical(
                self,
                "路径错误",
                f"无法创建目录:\n{str(e)}"
            )
            return False

        # 验证FFmpeg
        ffmpeg_path = self.ffmpeg_input.text() or "ffmpeg"
        try:
            subprocess.run(
                [ffmpeg_path, "-version"],
                capture_output=True,
                timeout=5,
                check=True
            )
        except Exception:
            reply = QMessageBox.warning(
                self,
                "FFmpeg警告",
                "FFmpeg路径无效或FFmpeg不可用。\n\n"
                "系统可能无法正常工作。\n"
                "是否仍要保存配置?",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No
            )
            if reply == QMessageBox.No:
                return False

        return True

    def save_settings(self):
        """保存配置"""
        if not self.validate_settings():
            return

        try:
            # 构建配置字典
            config = {
                "whisper_model": self.model_combo.currentText(),
                "gpu_enabled": self.gpu_enabled_check.isChecked(),
                "worker_count": self.worker_spin.value(),
                "ffmpeg_path": self.ffmpeg_input.text() or "ffmpeg",
                "temp_directory": self.temp_input.text(),
                "output_directory": self.output_input.text()
            }

            # 保存配置
            self.config_manager.config.update(config)
            self.config_manager.save_config()

            # 发送信号
            self.config_saved.emit(config)

            QMessageBox.information(
                self,
                "成功",
                "配置已保存!\n\n部分配置需要重启应用后生效。"
            )
            logger.info(f"配置已保存: {config}")
            self.accept()

        except Exception as e:
            QMessageBox.critical(
                self,
                "保存失败",
                f"保存配置时出错:\n{str(e)}"
            )
            logger.error(f"保存配置失败: {e}", exc_info=True)

    def load_settings(self):
        """加载配置"""
        try:
            config = self.config_manager.config

            # 加载Whisper配置
            model = config.get("whisper_model", "base")
            index = self.model_combo.findText(model)
            if index >= 0:
                self.model_combo.setCurrentIndex(index)

            # 加载GPU配置
            gpu_enabled = config.get("gpu_enabled", True)
            self.gpu_enabled_check.setChecked(gpu_enabled)

            # 加载性能配置
            worker_count = config.get("worker_count", 5)
            self.worker_spin.setValue(worker_count)

            # 加载路径配置
            ffmpeg_path = config.get("ffmpeg_path", "ffmpeg")
            self.ffmpeg_input.setText(ffmpeg_path)

            temp_dir = config.get("temp_directory", "temp")
            self.temp_input.setText(temp_dir)

            output_dir = config.get("output_directory", "output")
            self.output_input.setText(output_dir)

            logger.info("配置加载完成")

        except Exception as e:
            logger.error(f"加载配置失败: {e}", exc_info=True)
            QMessageBox.warning(
                self,
                "加载失败",
                f"加载配置时出错:\n{str(e)}\n\n将使用默认配置"
            )

    def reset_to_defaults(self):
        """恢复默认配置"""
        reply = QMessageBox.question(
            self,
            "确认重置",
            "确定要恢复默认配置吗?\n\n当前配置将被覆盖。",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )

        if reply == QMessageBox.Yes:
            # 重置为默认值
            self.model_combo.setCurrentText("base")
            self.gpu_enabled_check.setChecked(True)
            self.worker_spin.setValue(5)
            self.ffmpeg_input.setText("ffmpeg")
            self.temp_input.setText("temp")
            self.output_input.setText("output")

            logger.info("配置已重置为默认值")
            QMessageBox.information(self, "重置完成", "配置已恢复为默认值")
