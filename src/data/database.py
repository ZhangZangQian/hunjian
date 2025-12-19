"""
数据库初始化脚本
创建所有必需的表结构
"""

import sqlite3
from pathlib import Path
from datetime import datetime


class Database:
    """数据库管理类"""

    def __init__(self, db_path: str = "data/app_data.db"):
        """初始化数据库连接

        Args:
            db_path: 数据库文件路径
        """
        self.db_path = db_path
        self.conn = None

    def connect(self):
        """建立数据库连接"""
        if self.conn is None:
            self.conn = sqlite3.connect(self.db_path)
        return self.conn

    def close(self):
        """关闭数据库连接"""
        if self.conn:
            self.conn.close()
            self.conn = None

    def init_database(self):
        """初始化数据库表结构"""
        init_database(self.db_path)

    def __enter__(self):
        """上下文管理器入口"""
        self.connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """上下文管理器退出"""
        self.close()


def init_database(db_path: str = "data/app_data.db"):
    """初始化数据库,创建所有表"""

    # 确保data目录存在
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # 任务表
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS tasks (
        task_id TEXT PRIMARY KEY,
        video_path TEXT NOT NULL,
        video_name TEXT NOT NULL,
        video_duration REAL,
        file_size INTEGER,
        status TEXT NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        started_at TIMESTAMP,
        completed_at TIMESTAMP,
        worker_id TEXT,
        progress INTEGER DEFAULT 0,
        error_message TEXT,
        output_path TEXT
    )
    """)

    # 任务处理步骤表
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS task_steps (
        step_id INTEGER PRIMARY KEY AUTOINCREMENT,
        task_id TEXT NOT NULL,
        step_name TEXT NOT NULL,
        status TEXT NOT NULL,
        started_at TIMESTAMP,
        completed_at TIMESTAMP,
        duration REAL,
        result_data TEXT,
        FOREIGN KEY (task_id) REFERENCES tasks(task_id)
    )
    """)

    # 剪辑片段表
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS edit_segments (
        segment_id INTEGER PRIMARY KEY AUTOINCREMENT,
        task_id TEXT NOT NULL,
        start_time REAL NOT NULL,
        end_time REAL NOT NULL,
        reason TEXT,
        keyword_match TEXT,
        FOREIGN KEY (task_id) REFERENCES tasks(task_id)
    )
    """)

    # 系统日志表
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS system_logs (
        log_id INTEGER PRIMARY KEY AUTOINCREMENT,
        timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        level TEXT NOT NULL,
        component TEXT NOT NULL,
        message TEXT NOT NULL,
        task_id TEXT,
        worker_id TEXT
    )
    """)

    # 配置表
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS system_config (
        config_key TEXT PRIMARY KEY,
        config_value TEXT NOT NULL,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    # 创建索引
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_tasks_status ON tasks(status)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_tasks_created ON tasks(created_at)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_logs_timestamp ON system_logs(timestamp)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_logs_level ON system_logs(level)")

    conn.commit()
    conn.close()

    print(f"数据库初始化完成: {db_path}")


if __name__ == "__main__":
    init_database()
