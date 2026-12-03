"""Shared enums mirroring @bosvault/shared-models."""

from __future__ import annotations

from enum import StrEnum


class UserRoleEnum(StrEnum):
    ADMIN = "admin"
    USER = "user"
    MANAGER = "manager"
    VIEWER = "viewer"
    SUPER_ADMIN = "super_admin"
    SUPPORT_ADMIN = "support_admin"
    SITE_ADMIN = "site_admin"


class AccessRequestStatus(StrEnum):
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    COMPLETED = "COMPLETED"


class EmployeeStatusEnum(StrEnum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    ON_LEAVE = "on_leave"
    TERMINATED = "terminated"
    DEACTIVATED = "deactivated"


class NotificationType(StrEnum):
    INFO = "info"
    SUCCESS = "success"
    WARNING = "warning"
    ERROR = "error"


class WebSocketEvent(StrEnum):
    CONNECTION = "connection"
    DISCONNECT = "disconnect"
    ERROR = "error"
    NOTIFICATION = "notification"
    NOTIFICATION_READ = "notification:read"
    NOTIFICATION_CLEAR = "notification:clear"
    DASHBOARD_UPDATE = "dashboard:update"
    STATS_UPDATE = "stats:update"
    TICKET_CREATED = "ticket:created"
    TICKET_UPDATED = "ticket:updated"
    TICKET_ASSIGNED = "ticket:assigned"
    TICKET_RESOLVED = "ticket:resolved"
    TICKET_COMMENTED = "ticket:commented"
    ASSET_CREATED = "asset:created"
    ASSET_UPDATED = "asset:updated"
    ASSET_ASSIGNED = "asset:assigned"
    USER_STATUS = "user:status"
    USER_ONLINE = "user:online"
    USER_OFFLINE = "user:offline"
    SYSTEM_ALERT = "system:alert"
    SYSTEM_MAINTENANCE = "system:maintenance"
    NETWORK_STATS_UPDATE = "network:stats:update"
    NETWORK_METRICS = "network:metrics"
    NETWORK_HEALTH_CHANGE = "network:health:change"
    CONNECTION_EVENT = "network:connection:event"
