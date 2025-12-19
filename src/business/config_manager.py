"""
配置管理系统
支持Whisper模型选择、GPU加速、并发数量、路径配置
"""

import json
import os
import subprocess
from pathlib import Path
from typing import Dict, Any, Optional
from dataclasses import dataclass, asdict
from enum import Enum


class WhisperModel(Enum):
    """Whisper模型大小"""
    TINY = "tiny"     # 75MB, ~32x faster
    BASE = "base"     # 142MB, ~16x faster (推荐)
    SMALL = "small"   # 461MB, ~6x faster
    MEDIUM = "medium" # 1.5GB, ~2x faster


class VideoFormat(Enum):
    """视频输出格式"""
    MP4 = "mp4"
    AVI = "avi"


class VideoQuality(Enum):
    """视频质量预设"""
    FAST = "fast"
    MEDIUM = "medium"
    SLOW = "slow"


class DeviceType(Enum):
    """设备类型"""
    CPU = "cpu"
    CUDA = "cuda"


@dataclass
class SystemConfig:
    """系统配置"""
    # Whisper配置
    whisper_model: str = WhisperModel.BASE.value
    whisper_language: str = "zh"

    # GPU配置
    gpu_enabled: bool = True

    # 并发配置
    worker_count: int = 5

    # 路径配置
    ffmpeg_path: str = "ffmpeg"
    temp_dir: str = "temp"
    output_dir: str = "output"

    # 视频配置
    video_format: str = VideoFormat.MP4.value
    video_quality: str = VideoQuality.MEDIUM.value

    # 关键词配置
    keywords: list = None

    def __post_init__(self):
        if self.keywords is None:
            self.keywords = ["待货区", "待货", "货区"]


class ConfigManager:
    """配置管理器"""

    DEFAULT_CONFIG_PATH = "data/config.json"

    def __init__(self, config_path: Optional[str] = None):
        self.config_path = config_path or self.DEFAULT_CONFIG_PATH
        self.config: Optional[SystemConfig] = None
        self._ensure_config_dir()

    def _ensure_config_dir(self):
        """确保配置目录存在"""
        Path(self.config_path).parent.mkdir(parents=True, exist_ok=True)

    def load_config(self) -> SystemConfig:
        """加载配置"""
        if os.path.exists(self.config_path):
            try:
                with open(self.config_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self.config = SystemConfig(**data)
                    print(f"配置加载成功: {self.config_path}")
            except Exception as e:
                print(f"配置加载失败,使用默认配置: {e}")
                self.config = SystemConfig()
        else:
            print("配置文件不存在,创建默认配置")
            self.config = SystemConfig()
            self.save_config()

        return self.config

    def save_config(self, config: Optional[SystemConfig] = None):
        """保存配置"""
        if config:
            self.config = config

        if self.config is None:
            raise ValueError("配置未初始化")

        try:
            with open(self.config_path, 'w', encoding='utf-8') as f:
                json.dump(asdict(self.config), f, indent=2, ensure_ascii=False)
            print(f"配置保存成功: {self.config_path}")
        except Exception as e:
            print(f"配置保存失败: {e}")
            raise

    def validate_config(self) -> Dict[str, Any]:
        """验证配置有效性"""
        if self.config is None:
            self.load_config()

        validation_result = {
            "valid": True,
            "errors": [],
            "warnings": [],
            "info": {}
        }

        # 验证Whisper模型
        if self.config.whisper_model not in [m.value for m in WhisperModel]:
            validation_result["errors"].append(
                f"无效的Whisper模型: {self.config.whisper_model}"
            )
            validation_result["valid"] = False
        else:
            validation_result["info"]["whisper_model"] = self.config.whisper_model

        # 验证并发数量
        if not 1 <= self.config.worker_count <= 10:
            validation_result["errors"].append(
                f"并发数量必须在1-10之间,当前: {self.config.worker_count}"
            )
            validation_result["valid"] = False

        # 验证FFmpeg
        ffmpeg_available = self._check_ffmpeg()
        if not ffmpeg_available:
            validation_result["errors"].append(
                f"FFmpeg不可用,路径: {self.config.ffmpeg_path}"
            )
            validation_result["valid"] = False
        else:
            validation_result["info"]["ffmpeg"] = "可用"

        # 检测GPU
        gpu_available = self._check_gpu()
        if self.config.gpu_enabled and not gpu_available:
            validation_result["warnings"].append(
                "GPU加速已启用但GPU不可用,将自动切换到CPU模式"
            )
            validation_result["info"]["gpu"] = "不可用(将使用CPU)"
        elif self.config.gpu_enabled and gpu_available:
            validation_result["info"]["gpu"] = "可用"
        else:
            validation_result["info"]["gpu"] = "已禁用"

        # 验证路径
        for path_name in ['temp_dir', 'output_dir']:
            path_value = getattr(self.config, path_name)
            path = Path(path_value)
            if not path.exists():
                try:
                    path.mkdir(parents=True, exist_ok=True)
                    validation_result["info"][path_name] = f"已创建: {path_value}"
                except Exception as e:
                    validation_result["errors"].append(
                        f"{path_name}路径无法创建: {path_value}, 错误: {e}"
                    )
                    validation_result["valid"] = False
            else:
                validation_result["info"][path_name] = f"存在: {path_value}"

        return validation_result

    def _check_ffmpeg(self) -> bool:
        """检查FFmpeg是否可用"""
        try:
            result = subprocess.run(
                [self.config.ffmpeg_path, "-version"],
                capture_output=True,
                timeout=5
            )
            return result.returncode == 0
        except Exception:
            return False

    def _check_gpu(self) -> bool:
        """检测GPU是否可用"""
        try:
            # 尝试执行nvidia-smi
            result = subprocess.run(
                ["nvidia-smi"],
                capture_output=True,
                timeout=5
            )
            if result.returncode == 0:
                return True
        except Exception:
            pass

        # 尝试检测PyTorch CUDA
        try:
            import torch
            if torch.cuda.is_available():
                return True
        except ImportError:
            pass

        return False

    def get_device(self) -> str:
        """获取实际使用的设备"""
        if self.config.gpu_enabled and self._check_gpu():
            return "cuda"
        return "cpu"

    def update_config(self, **kwargs):
        """更新配置"""
        if self.config is None:
            self.load_config()

        for key, value in kwargs.items():
            if hasattr(self.config, key):
                setattr(self.config, key, value)
            else:
                raise ValueError(f"未知的配置项: {key}")

        self.save_config()

    def reset_to_default(self):
        """重置为默认配置"""
        self.config = SystemConfig()
        self.save_config()
        print("配置已重置为默认值")

    def get_config_summary(self) -> str:
        """获取配置摘要"""
        if self.config is None:
            self.load_config()

        device = self.get_device()

        summary = f"""
=== 系统配置摘要 ===
Whisper模型: {self.config.whisper_model}
GPU加速: {'启用' if self.config.gpu_enabled else '禁用'} (实际使用: {device.upper()})
并发数量: {self.config.worker_count}
临时目录: {self.config.temp_dir}
输出目录: {self.config.output_dir}
FFmpeg路径: {self.config.ffmpeg_path}
视频格式: {self.config.video_format}
视频质量: {self.config.video_quality}
关键词: {', '.join(self.config.keywords)}
"""
        return summary


# 全局配置实例
_config_manager = None


def get_config_manager() -> ConfigManager:
    """获取全局配置管理器实例"""
    global _config_manager
    if _config_manager is None:
        _config_manager = ConfigManager()
        _config_manager.load_config()
    return _config_manager


if __name__ == "__main__":
    # 测试配置管理器
    config_mgr = ConfigManager("test_config.json")
    config_mgr.load_config()

    print(config_mgr.get_config_summary())

    # 验证配置
    validation = config_mgr.validate_config()
    print("\n配置验证结果:")
    print(f"有效: {validation['valid']}")
    if validation['errors']:
        print("错误:")
        for error in validation['errors']:
            print(f"  - {error}")
    if validation['warnings']:
        print("警告:")
        for warning in validation['warnings']:
            print(f"  - {warning}")
    if validation['info']:
        print("信息:")
        for key, value in validation['info'].items():
            print(f"  - {key}: {value}")
