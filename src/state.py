from typing import Literal, Optional, TypedDict

from pydantic import BaseModel, Field


class Message(TypedDict):
    speaker: str
    time: str
    text: str


class Task(TypedDict):
    id: str
    content: str
    assignee: Optional[str]
    deadline_raw: Optional[str]
    deadline: Optional[str]
    priority: Optional[Literal["high", "medium", "low"]]
    status: Literal["confirmed", "needs_review"]
    source_quote: str
    resolution_quotes: list[str]
    completed: bool


class Gap(TypedDict):
    task_id: str
    type: Literal["assignee", "deadline"]


class ReviewItem(TypedDict):
    task_id: str
    type: Literal["assignee", "deadline", "deadline_normalization"]
    reason: str


class BoardGroup(TypedDict):
    assignee: str
    tasks: list[Task]


class BoardData(TypedDict):
    groups: list[BoardGroup]
    needs_review: list[ReviewItem]
    completed: list[Task]


class TeamTaskState(TypedDict):
    raw_text: str
    reference_date: str
    messages: list[Message]
    members: list[str]
    tasks: list[Task]
    gaps: list[Gap]
    needs_review: list[ReviewItem]
    iteration: int
    board: Optional[BoardData]


class ExtractedTask(BaseModel):
    content: str = Field(description="할 일 내용")
    assignee: Optional[str] = Field(default=None, description="담당자")
    deadline_raw: Optional[str] = Field(default=None, description="기한 원문")
    source_quote: str = Field(description="근거가 된 실제 대화 한 줄")
    completed: bool = Field(
        default=False,
        description="대화에서 이미 끝냈다고 명확히 밝혀진 할 일이면 True",
    )
    completion_quote: Optional[str] = Field(
        default=None,
        description="완료를 밝힌 실제 대화 한 줄. completed=True일 때만 채운다",
    )


class ExtractResult(BaseModel):
    tasks: list[ExtractedTask]


class ResolveDecision(BaseModel):
    task_id: str
    field: Literal["assignee", "deadline"]
    value: Optional[str] = None
    confident: bool
    reason: str
    source_quote: Optional[str] = None


class ResolveResult(BaseModel):
    decisions: list[ResolveDecision]
