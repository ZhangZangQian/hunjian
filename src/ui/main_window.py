"""
主窗口界面
提供用户交互的主界面
"""

from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QFileDialog, QListWidget,
    QProgressBar, QMenuBar, QAction, QStatusBar,
    QMessageBox, QListWidgetItem
)
from PyQt5.QtCore import Qt, pyqtSignal, QTimer
from PyQt5.QtGui import QIcon
from typing import List, Optional
import os

from utils.logger import get_logger


logger = get_logger("MainWindow")


class MainWindow(QMainWindow):
    """主应用窗口"""

    # 信号定义
    videos_imported = pyqtSignal(list)  # 导入视频信号
    start_batch_clicked = pyqtSignal()  # 开始批处理信号
    pause_clicked = pyqtSignal()        # 暂停信号
    resume_clicked = pyqtSignal()       # 恢复信号
    cancel_clicked = pyqtSignal(str)    # 取消任务信号

    def __init__(self):
        super().__init__()
        self.imported_videos: List[str] = []
        self.is_processing = False
        self.init_ui()
        logger.info("主窗口初始化完成")

    def init_ui(self):
        """初始化界面布局"""
        self.setWindowTitle("舌媚待货混剪系统 v1.0")
        self.setGeometry(100, 100, 1000, 700)

        # 创建中央部件
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        # 主布局
        main_layout = QVBoxLayout()
        central_widget.setLayout(main_layout)

        # 顶部标题
        title_label = QLabel("舌媚待货混剪系统")
        title_label.setStyleSheet("font-size: 24px; font-weight: bold; padding: 10px;")
        title_label.setAlignment(Qt.AlignCenter)
        main_layout.addWidget(title_label)

        # 导入按钮区域
        import_layout = QHBoxLayout()
        self.import_btn = QPushButton("导入视频文件")
        self.import_btn.setFixedHeight(40)
        self.import_btn.clicked.connect(self.on_import_videos)
        import_layout.addWidget(self.import_btn)

        self.clear_btn = QPushButton("清空列表")
        self.clear_btn.setFixedHeight(40)
        self.clear_btn.clicked.connect(self.on_clear_list)
        import_layout.addWidget(self.clear_btn)

        main_layout.addLayout(import_layout)

        # 视频列表
        self.video_list = QListWidget()
        self.video_list.setStyleSheet("font-size: 14px;")
        main_layout.addWidget(QLabel("待处理视频列表:"))
        main_layout.addWidget(self.video_list)

        # 控制按钮区域
        control_layout = QHBoxLayout()

        self.start_btn = QPushButton("开始批处理")
        self.start_btn.setFixedHeight(50)
        self.start_btn.setStyleSheet("font-size: 16px; font-weight: bold;")
        self.start_btn.clicked.connect(self.on_start_batch)
        control_layout.addWidget(self.start_btn)

        self.pause_resume_btn = QPushButton("暂停")
        self.pause_resume_btn.setFixedHeight(50)
        self.pause_resume_btn.setEnabled(False)
        self.pause_resume_btn.clicked.connect(self.on_pause_resume)
        control_layout.addWidget(self.pause_resume_btn)

        main_layout.addLayout(control_layout)

        # 整体进度条
        progress_layout = QVBoxLayout()
        progress_layout.addWidget(QLabel("整体进度:"))
        self.overall_progress = QProgressBar()
        self.overall_progress.setValue(0)
        progress_layout.addWidget(self.overall_progress)
        main_layout.addLayout(progress_layout)

        # 设置菜单栏
        self.setup_menu()

        # 状态栏
        self.statusBar().showMessage("就绪")

    def setup_menu(self):
        """配置菜单栏"""
        menubar = self.menuBar()

        # 文件菜单
        file_menu = menubar.addMenu("文件")

        import_action = QAction("导入视频", self)
        import_action.triggered.connect(self.on_import_videos)
        file_menu.addAction(import_action)

        file_menu.addSeparator()

        exit_action = QAction("退出", self)
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)

        # 设置菜单
        settings_menu = menubar.addMenu("设置")

        config_action = QAction("系统配置", self)
        config_action.triggered.connect(self.on_show_settings)
        settings_menu.addAction(config_action)

        # 帮助菜单
        help_menu = menubar.addMenu("帮助")

        about_action = QAction("关于", self)
        about_action.triggered.connect(self.on_show_about)
        help_menu.addAction(about_action)

    def on_import_videos(self):
        """导入视频处理"""
        files, _ = QFileDialog.getOpenFileNames(
            self,
            "选择视频文件",
            "",
            "视频文件 (*.mp4 *.avi *.mov *.mkv *.flv);;所有文件 (*.*)"
        )

        if files:
            for file_path in files:
                if file_path not in self.imported_videos:
                    self.imported_videos.append(file_path)
                    file_name = os.path.basename(file_path)
                    self.video_list.addItem(file_name)

            logger.info(f"导入了 {len(files)} 个视频文件")
            self.statusBar().showMessage(f"已导入 {len(files)} 个视频")
            self.videos_imported.emit(files)

    def on_clear_list(self):
        """清空视频列表"""
        if self.is_processing:
            QMessageBox.warning(self, "警告", "正在处理中,无法清空列表")
            return

        self.imported_videos.clear()
        self.video_list.clear()
        self.overall_progress.setValue(0)
        logger.info("视频列表已清空")
        self.statusBar().showMessage("列表已清空")

    def on_start_batch(self):
        """启动批处理"""
        if not self.imported_videos:
            QMessageBox.warning(self, "提示", "请先导入视频文件")
            return

        self.is_processing = True
        self.start_btn.setEnabled(False)
        self.import_btn.setEnabled(False)
        self.pause_resume_btn.setEnabled(True)

        logger.info(f"开始批处理 {len(self.imported_videos)} 个视频")
        self.statusBar().showMessage("批处理已启动...")
        self.start_batch_clicked.emit()

    def on_pause_resume(self):
        """暂停/恢复控制"""
        if self.pause_resume_btn.text() == "暂停":
            self.pause_resume_btn.setText("恢复")
            self.statusBar().showMessage("处理已暂停")
            self.pause_clicked.emit()
            logger.info("批处理已暂停")
        else:
            self.pause_resume_btn.setText("暂停")
            self.statusBar().showMessage("处理已恢复")
            self.resume_clicked.emit()
            logger.info("批处理已恢复")

    def on_show_settings(self):
        """显示配置界面"""
        from ui.settings_view import SettingsView
        from business.config_manager import ConfigManager

        try:
            config_manager = ConfigManager()
            settings_dialog = SettingsView(self, config_manager)

            # 连接配置保存信号
            settings_dialog.config_saved.connect(self.on_config_updated)

            settings_dialog.exec_()
        except Exception as e:
            logger.error(f"打开配置界面失败: {e}", exc_info=True)
            QMessageBox.critical(
                self,
                "错误",
                f"无法打开配置界面:\n{str(e)}"
            )

    def on_config_updated(self, config: dict):
        """配置更新处理"""
        logger.info(f"配置已更新: {config}")
        self.statusBar().showMessage("配置已更新,部分配置需要重启应用后生效")

    def on_show_about(self):
        """显示关于信息"""
        QMessageBox.about(
            self,
            "关于",
            "舌媚待货混剪系统 v1.0\n\n"
            "自动化视频混剪工具\n"
            "基于 Whisper 语音识别和智能场景分析\n\n"
            "Copyright © 2025"
        )

    def update_overall_progress(self, value: int):
        """更新整体进度"""
        self.overall_progress.setValue(value)

    def on_task_completed(self):
        """任务完成处理"""
        self.is_processing = False
        self.start_btn.setEnabled(True)
        self.import_btn.setEnabled(True)
        self.pause_resume_btn.setEnabled(False)
        self.pause_resume_btn.setText("暂停")
        self.statusBar().showMessage("所有任务已完成")

        QMessageBox.information(self, "完成", "所有视频处理完成!")
        logger.info("批处理任务全部完成")

    def closeEvent(self, event):
        """窗口关闭事件"""
        if self.is_processing:
            reply = QMessageBox.question(
                self,
                "确认退出",
                "正在处理中,确定要退出吗?",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No
            )

            if reply == QMessageBox.Yes:
                logger.info("用户确认退出")
                event.accept()
            else:
                event.ignore()
        else:
            logger.info("主窗口关闭")
            event.accept()


if __name__ == "__main__":
    import sys
    from PyQt5.QtWidgets import QApplication

    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())
