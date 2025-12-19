"""
进度显示组件
实时展示任务处理进度和工作池状态
"""

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QProgressBar, QGroupBox, QListWidget
)
from PyQt5.QtCore import Qt, pyqtSlot
from typing import Dict

from utils.logger import get_logger


logger = get_logger("ProgressView")


class ProgressView(QWidget):
    """实时进度显示组件"""

    def __init__(self):
        super().__init__()
        self.task_progress_bars = {}
        self.worker_status_labels = {}
        self.init_ui()

    def init_ui(self):
        """初始化界面"""
        layout = QVBoxLayout()
        self.setLayout(layout)

        # 工作池状态区域
        worker_group = QGroupBox("工作池状态")
        worker_layout = QVBoxLayout()
        worker_group.setLayout(worker_layout)

        for i in range(5):  # 5个Worker
            worker_id = f"Worker-{i+1}"
            status_layout = QHBoxLayout()

            label = QLabel(f"{worker_id}:")
            label.setFixedWidth(80)
            status_layout.addWidget(label)

            status_label = QLabel("空闲")
            status_label.setStyleSheet("color: gray;")
            status_layout.addWidget(status_label)

            self.worker_status_labels[worker_id] = status_label
            worker_layout.addLayout(status_layout)

        layout.addWidget(worker_group)

        # 任务进度区域
        task_group = QGroupBox("任务进度")
        task_layout = QVBoxLayout()
        task_group.setLayout(task_layout)

        self.task_list = QListWidget()
        task_layout.addWidget(self.task_list)

        layout.addWidget(task_group)

    @pyqtSlot(str, int)
    def update_task_progress(self, task_id: str, progress: int):
        """更新任务进度"""
        # TODO: 实现任务进度更新逻辑
        logger.debug(f"任务 {task_id} 进度: {progress}%")

    @pyqtSlot(str, str)
    def update_worker_status(self, worker_id: str, status: str):
        """更新Worker状态"""
        if worker_id in self.worker_status_labels:
            label = self.worker_status_labels[worker_id]
            label.setText(status)

            # 根据状态设置颜色
            if status == "空闲":
                label.setStyleSheet("color: gray;")
            elif status == "处理中":
                label.setStyleSheet("color: green; font-weight: bold;")
            elif status == "错误":
                label.setStyleSheet("color: red; font-weight: bold;")

            logger.debug(f"{worker_id} 状态更新: {status}")

    def add_task(self, task_id: str, video_name: str):
        """添加任务到列表"""
        self.task_list.addItem(f"{task_id}: {video_name}")
        logger.debug(f"添加任务到进度视图: {video_name}")

    def clear_tasks(self):
        """清空任务列表"""
        self.task_list.clear()
        for worker_id in self.worker_status_labels:
            self.update_worker_status(worker_id, "空闲")
