import apiClient from '@/lib/api-client';

export type IssueType = 'incident' | 'service_request' | 'bug' | 'task' | 'change';
export type TicketStatus = 'open' | 'in_progress' | 'resolved' | 'closed' | 'cancelled';
export type TicketPriority = 'low' | 'medium' | 'high' | 'urgent';
export type TicketCategory =
    | 'hardware'
    | 'software'
    | 'network'
    | 'email'
    | 'access'
    | 'real_estate'
    | 'other';

export interface ChecklistItem {
    id: string;
    title: string;
    done: boolean;
}

export interface JiraIssue {
    id: number;
    ticketCode: string;
    companyId: number;
    subject: string;
    description: string;
    category: TicketCategory;
    priority: TicketPriority;
    severity: string;
    status: TicketStatus;
    issueType: IssueType;
    projectKey: string;
    storyPoints: number | null;
    labels: string[];
    sprintName: string | null;
    epicName: string | null;
    parentTicketId: number | null;
    checklist: ChecklistItem[];
    boardOrder: number;
    assignAdminId: number | null;
    assigneeName: string | null;
    assigneeEmail: string | null;
    reporterId: number | null;
    reporterName: string;
    reporterEmail: string | null;
    department: string | null;
    location: string | null;
    assignedGroup: string | null;
    timeSpentMinutes: number;
    slaDeadline: string | null;
    slaState: 'on_track' | 'at_risk' | 'breached' | 'met';
    escalationLevel: number;
    resolvedAt: string | null;
    rootCause: string | null;
    resolutionSummary: string | null;
    closureRemarks: string | null;
    internalNotes: string | null;
    userRating: number | null;
    userFeedback: string | null;
    commentCount: number;
    createdAt: string;
    updatedAt: string;
}

export interface JiraComment {
    id: number;
    comment: string;
    commentBy: 'employee' | 'admin' | 'system';
    authorId: number | null;
    authorName: string;
    createdAt: string;
}

export interface JiraWorkLog {
    id: number;
    technicianId: number | null;
    technicianName: string;
    timeSpentMinutes: number;
    description: string | null;
    startTime: string | null;
    endTime: string | null;
    createdAt: string;
}

export interface JiraStatusHistory {
    id: number;
    oldStatus: TicketStatus | null;
    newStatus: TicketStatus;
    changedById: number | null;
    changedByName: string;
    changedAt: string;
}

export interface JiraIssueDetail extends JiraIssue {
    comments: JiraComment[];
    workLogs: JiraWorkLog[];
    statusHistory: JiraStatusHistory[];
}

export interface TicketAssignee {
    id: number;
    fullName: string;
    email: string;
    role: string;
}

export interface JiraBoardPayload {
    items: JiraIssue[];
    columns: {
        open: JiraIssue[];
        in_progress: JiraIssue[];
        resolved: JiraIssue[];
        closed: JiraIssue[];
    };
    summary: {
        total: number;
        open: number;
        inProgress: number;
        resolved: number;
        closed: number;
        breached: number;
        totalMinutesLogged: number;
    };
}

export const ticketsApi = {
    async getBoard(params?: {
        status?: string;
        priority?: string;
        issueType?: string;
        assigneeId?: number;
        search?: string;
        mineOnly?: boolean;
    }): Promise<{ status: boolean; data: JiraBoardPayload; message: string }> {
        const { data } = await apiClient.get('/tickets/board', { params });
        return data;
    },

    async listAssignees(): Promise<{ status: boolean; data: TicketAssignee[] }> {
        const { data } = await apiClient.get('/tickets/assignees');
        return data;
    },

    async getIssue(ticketId: number): Promise<{ status: boolean; data: JiraIssueDetail }> {
        const { data } = await apiClient.get(`/tickets/${ticketId}`);
        return data;
    },

    async createIssue(payload: {
        subject: string;
        description?: string;
        category?: TicketCategory;
        priority?: TicketPriority;
        issueType?: IssueType;
        projectKey?: string;
        storyPoints?: number | null;
        labels?: string[];
        sprintName?: string;
        epicName?: string;
        checklist?: ChecklistItem[];
        assignAdminId?: number | null;
        department?: string;
        location?: string;
        assignedGroup?: string;
        customFields?: Record<string, any>;
        autoTriage?: boolean;
    }) {
        const { data } = await apiClient.post('/tickets', payload);
        return data;
    },

    async updateIssue(ticketId: number, payload: Record<string, any>) {
        const { data } = await apiClient.put(`/tickets/${ticketId}`, payload);
        return data;
    },

    async transitionIssue(
        ticketId: number,
        payload: { status: TicketStatus; resolutionSummary?: string; closureRemarks?: string }
    ) {
        const { data } = await apiClient.post(`/tickets/${ticketId}/transition`, payload);
        return data;
    },

    async addComment(ticketId: number, comment: string) {
        const { data } = await apiClient.post(`/tickets/${ticketId}/comments`, { comment });
        return data;
    },

    async addWorkLog(ticketId: number, payload: { timeSpentMinutes: number; description?: string }) {
        const { data } = await apiClient.post(`/tickets/${ticketId}/work-logs`, payload);
        return data;
    },

    async rateIssue(ticketId: number, payload: { rating: number; feedback?: string }) {
        const { data } = await apiClient.post(`/tickets/${ticketId}/csat`, payload);
        return data;
    },

    async deleteIssue(ticketId: number) {
        const { data } = await apiClient.delete(`/tickets/${ticketId}`);
        return data;
    },
};
