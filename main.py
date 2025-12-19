#!/usr/bin/env python3
"""
社媒带货混剪系统 - 主入口
"""

import sys
import os
from pathlib import Path

# 添加src目录到Python路径
sys.path.insert(0, str(Path(__file__).parent / "src"))


def main():
    """主函数"""
    try:
        from PySide6.QtWidgets import QApplication
        from ui.main_window import MainWindow

        # 创建应用
        app = QApplication(sys.argv)
        app.setApplicationName("社媒带货混剪系统")
        app.setOrganizationName("BMAD")

        # 创建主窗口
        window = MainWindow()
        window.show()

        # 运行应用
        sys.exit(app.exec())

    except ImportError as e:
        print(f"错误: 缺少依赖库 - {e}")
        print("请运行: pip install -r requirements.txt")
        sys.exit(1)
    except Exception as e:
        print(f"启动失败: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
