"""
数据模型定义
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, List
from enum import Enum


class TaskStatus(Enum):
    """任务状态枚举"""
    PENDING = "PENDING"
    QUEUED = "QUEUED"
    PROCESSING = "PROCESSING"
    PAUSED = "PAUSED"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


class StepName(Enum):
    """处理步骤枚举"""
    EXTRACT_AUDIO = "EXTRACT_AUDIO"
    TRANSCRIBE = "TRANSCRIBE"
    ANALYZE_SCENE = "ANALYZE_SCENE"
    GENERATE_PLAN = "GENERATE_PLAN"
    EXECUTE_EDIT = "EXECUTE_EDIT"
    GENERATE_SUBTITLE = "GENERATE_SUBTITLE"


@dataclass
class Task:
    """任务数据模型"""
    task_id: str
    video_path: str
    video_name: str
    status: TaskStatus = TaskStatus.PENDING
    video_duration: Optional[float] = None
    file_size: Optional[int] = None
    created_at: datetime = field(default_factory=datetime.now)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    worker_id: Optional[str] = None
    progress: int = 0
    error_message: Optional[str] = None
    output_path: Optional[str] = None

    @classmethod
    def from_db_row(cls, row: tuple) -> 'Task':
        """从数据库行创建Task对象"""
        return cls(
            task_id=row[0],
            video_path=row[1],
            video_name=row[2],
            video_duration=row[3],
            file_size=row[4],
            status=TaskStatus(row[5]),
            created_at=datetime.fromisoformat(row[6]) if row[6] else None,
            started_at=datetime.fromisoformat(row[7]) if row[7] else None,
            completed_at=datetime.fromisoformat(row[8]) if row[8] else None,
            worker_id=row[9],
            progress=row[10],
            error_message=row[11],
            output_path=row[12]
        )


@dataclass
class TaskStep:
    """任务步骤数据模型"""
    step_id: Optional[int]
    task_id: str
    step_name: StepName
    status: TaskStatus
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    duration: Optional[float] = None
    result_data: Optional[str] = None


@dataclass
class EditSegment:
    """剪辑片段数据模型"""
    segment_id: Optional[int]
    task_id: str
    start_time: float
    end_time: float
    reason: Optional[str] = None
    keyword_match: Optional[str] = None

    def __repr__(self):
        return f"Segment({self.start_time:.2f}s - {self.end_time:.2f}s)"


@dataclass
class TimeSegment:
    """时间段"""
    start: float
    end: float

    @property
    def duration(self) -> float:
        return self.end - self.start

    def __repr__(self):
        return f"TimeSegment({self.start:.2f}s - {self.end:.2f}s)"


@dataclass
class TranscriptResult:
    """转录结果"""
    text: str
    segments: List[dict]
    language: str


@dataclass
class SceneAnalysis:
    """场景分析结果"""
    duration: float
    fps: float
    scene_changes: List[dict]
    face_appearances: List[dict]
    brightness_curve: List[dict]


@dataclass
class EditPlan:
    """剪辑方案"""
    segments: List[TimeSegment]
    keyword_matches: List[dict] = field(default_factory=list)
    reason: str = ""
