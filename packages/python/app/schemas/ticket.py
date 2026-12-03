"""Pydantic schemas for Jira-style Helpdesk / Issue Tracking."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

IssueTypeLiteral = Literal["incident", "service_request", "bug", "task", "change"]
TicketStatusLiteral = Literal["open", "in_progress", "resolved", "closed", "cancelled"]
PriorityLiteral = Literal["low", "medium", "high", "urgent"]
CategoryLiteral = Literal[
    "hardware", "software", "network", "email", "access", "real_estate", "other"
]


class ChecklistItemSchema(BaseModel):
    id: str
    title: str
    done: bool = False


class TicketCreateSchema(BaseModel):
    subject: str = Field(..., min_length=2, max_length=500)
    description: str | None = None
    category: CategoryLiteral = "other"
    priority: PriorityLiteral = "medium"
    severity: Literal["low", "medium", "high", "critical"] | None = "medium"
    issueType: IssueTypeLiteral = "task"
    projectKey: str = Field(default="IT", min_length=2, max_length=12)
    storyPoints: int | None = Field(default=None, ge=0, le=100)
    labels: list[str] = Field(default_factory=list)
    sprintName: str | None = "Active Sprint"
    epicName: str | None = None
    parentTicketId: int | None = None
    checklist: list[ChecklistItemSchema] = Field(default_factory=list)
    assignAdminId: int | None = None
    employeeId: int | None = None
    department: str | None = None
    location: str | None = None
    contactEmail: str | None = None
    contactNumber: str | None = None
    assignedGroup: str | None = None
    expectedCompletionDate: datetime | None = None
    customFields: dict[str, Any] | None = None
    autoTriage: bool = False


class TicketUpdateSchema(BaseModel):
    subject: str | None = Field(default=None, min_length=2, max_length=500)
    description: str | None = None
    category: CategoryLiteral | None = None
    priority: PriorityLiteral | None = None
    severity: Literal["low", "medium", "high", "critical"] | None = None
    status: TicketStatusLiteral | None = None
    issueType: IssueTypeLiteral | None = None
    projectKey: str | None = Field(default=None, min_length=2, max_length=12)
    storyPoints: int | None = Field(default=None, ge=0, le=100)
    labels: list[str] | None = None
    sprintName: str | None = None
    epicName: str | None = None
    parentTicketId: int | None = None
    checklist: list[ChecklistItemSchema] | None = None
    boardOrder: int | None = None
    assignAdminId: int | None = None
    assignedGroup: str | None = None
    department: str | None = None
    location: str | None = None
    internalNotes: str | None = None
    rootCause: str | None = None
    resolutionSummary: str | None = None
    closureRemarks: str | None = None
    expectedCompletionDate: datetime | None = None


class TicketTransitionSchema(BaseModel):
    status: TicketStatusLiteral
    resolutionSummary: str | None = None
    closureRemarks: str | None = None
    boardOrder: int | None = None


class TicketCommentCreateSchema(BaseModel):
    comment: str = Field(..., min_length=1, max_length=5000)
    commentBy: Literal["employee", "admin", "system"] | None = None


class TicketWorkLogCreateSchema(BaseModel):
    timeSpentMinutes: int = Field(..., ge=1, le=10080)
    description: str | None = Field(default=None, max_length=2000)
    startTime: datetime | None = None
    endTime: datetime | None = None


class TicketCsatSchema(BaseModel):
    rating: int = Field(..., ge=1, le=5)
    feedback: str | None = Field(default=None, max_length=2000)
