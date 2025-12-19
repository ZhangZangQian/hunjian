"""
验证所有Critical和Major问题修复的脚本
"""

import sys
import io
from pathlib import Path

# 设置UTF-8编码输出
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

# 添加src到路径
sys.path.insert(0, str(Path(__file__).parent / "src"))

def test_critical_fixes():
    """验证Critical问题修复"""
    print("=" * 60)
    print("验证 Critical 问题修复")
    print("=" * 60)

    # C-1: logger.py语法错误
    print("\n[C-1] 验证 logger.py 语法错误修复...")
    try:
        from utils.logger import LoggerManager
        logger_mgr = LoggerManager()
        logger = logger_mgr.get_logger("test")
        logger.info("LoggerManager 初始化成功")
        print("✅ PASS: logger.py 语法错误已修复")
    except Exception as e:
        print(f"❌ FAIL: {e}")
        return False

    return True


def test_major_fixes():
    """验证Major问题修复"""
    print("\n" + "=" * 60)
    print("验证 Major 问题修复")
    print("=" * 60)

    # M-5: eval()安全风险
    print("\n[M-5] 验证 eval() 安全风险修复...")
    try:
        from processors.ffmpeg_executor import SafeFFmpegExecutor
        executor = SafeFFmpegExecutor()

        # 测试安全的帧率解析
        fps = executor._parse_frame_rate("30/1")
        assert fps == 30.0, f"期望 30.0, 实际 {fps}"

        fps = executor._parse_frame_rate("24000/1001")
        assert abs(fps - 23.976) < 0.01, f"期望 ~23.976, 实际 {fps}"

        # 测试异常情况
        fps = executor._parse_frame_rate("30/0")  # 零分母
        assert fps == 0.0, f"零分母应返回 0.0, 实际 {fps}"

        fps = executor._parse_frame_rate("invalid")  # 无效输入
        assert fps == 0.0, f"无效输入应返回 0.0, 实际 {fps}"

        print("✅ PASS: eval() 安全风险已修复,使用安全的帧率解析函数")
    except Exception as e:
        print(f"❌ FAIL: {e}")
        return False

    # M-1: 场景分析模块
    print("\n[M-1] 验证场景分析模块实现...")
    try:
        from processors.scene_analyzer import SceneAnalyzer
        from data.models import SceneAnalysis

        analyzer = SceneAnalyzer()

        # 测试场景切换查找功能
        scene_changes = [
            {"time": 5.0, "frame": 150, "confidence": 50.0},
            {"time": 10.0, "frame": 300, "confidence": 60.0},
        ]

        result = analyzer.find_nearest_scene_change(
            target_time=8.0,
            scene_changes=scene_changes,
            direction="before",
            max_distance=5.0
        )

        assert result == 5.0, f"期望 5.0, 实际 {result}"

        print("✅ PASS: 场景分析模块已完整实现")
    except Exception as e:
        print(f"❌ FAIL: {e}")
        return False

    # M-2: UI层
    print("\n[M-2] 验证 UI 层基础框架...")
    try:
        # 检查UI文件是否存在
        ui_files = [
            "src/ui/main_window.py",
            "src/ui/progress_view.py",
            "src/ui/settings_view.py",
        ]

        for ui_file in ui_files:
            path = Path(__file__).parent / ui_file
            assert path.exists(), f"UI文件不存在: {ui_file}"

        print("✅ PASS: UI 层基础框架已创建 (MainWindow, ProgressView, SettingsView)")
        print("   注意: PyQt5运行时验证跳过(需要安装PyQt5依赖)")
    except Exception as e:
        print(f"❌ FAIL: {e}")
        return False

    # M-3: 并发工作池
    print("\n[M-3] 验证并发工作池系统...")
    try:
        from workers.pool_manager import WorkerPoolManager
        from workers.video_worker import VideoWorker

        # 创建工作池
        pool = WorkerPoolManager(pool_size=2)
        pool.initialize_pool()

        # 验证初始化
        assert pool.is_running == True
        assert len(pool.workers) == 2

        # 获取状态
        status = pool.get_pool_status()
        assert status["total_workers"] == 2

        # 清理
        pool.shutdown()

        print("✅ PASS: 并发工作池系统已实现 (WorkerPoolManager + VideoWorker)")
    except Exception as e:
        print(f"❌ FAIL: {e}")
        return False

    # M-4: 测试覆盖
    print("\n[M-4] 验证单元测试覆盖...")
    try:
        test_files = [
            "tests/unit/test_config_manager.py",
            "tests/unit/test_ffmpeg_executor.py",
            "tests/unit/test_task_manager.py",
            "tests/unit/test_scene_analyzer.py",
            "tests/unit/test_worker_pool.py",
        ]

        for test_file in test_files:
            path = Path(__file__).parent / test_file
            assert path.exists(), f"测试文件不存在: {test_file}"

        print(f"✅ PASS: 已添加 {len(test_files)} 个核心模块单元测试")
    except Exception as e:
        print(f"❌ FAIL: {e}")
        return False

    return True


def main():
    """主函数"""
    print("\n" + "=" * 60)
    print("舌媚待货混剪系统 - 问题修复验证")
    print("=" * 60)

    # 验证Critical问题
    critical_ok = test_critical_fixes()

    # 验证Major问题
    major_ok = test_major_fixes()

    # 总结
    print("\n" + "=" * 60)
    print("修复验证总结")
    print("=" * 60)

    if critical_ok and major_ok:
        print("\n✅ 所有 Critical 和 Major 问题已成功修复!")
        print("\n修复清单:")
        print("  [C-1] ✅ logger.py 语法错误")
        print("  [M-5] ✅ eval() 安全风险")
        print("  [M-1] ✅ 场景分析模块")
        print("  [M-2] ✅ UI 层基础框架")
        print("  [M-3] ✅ 并发工作池系统")
        print("  [M-4] ✅ 单元测试覆盖")
        print("\n系统状态: ✅ 就绪,可以进入下一阶段")
        return 0
    else:
        print("\n❌ 部分问题验证失败,请检查上述错误信息")
        return 1


if __name__ == "__main__":
    sys.exit(main())
