'use client';

import React, { useCallback, useEffect, useState } from 'react';
import {
    AlertTriangle,
    ArrowRight,
    CheckSquare,
    Clock,
    Kanban,
    LayoutList,
    MessageSquare,
    Plus,
    RefreshCw,
    Search,
    Sparkles,
    Ticket,
    User,
} from 'lucide-react';
import { PageHeader } from '@/components/ui/PageHeader';
import { Badge } from '@/components/ui/Badge';
import { useAuth } from '@/contexts/AuthContext';
import { getSocket } from '@/lib/socket';
import {
    JiraBoardPayload,
    JiraIssue,
    TicketAssignee,
    TicketPriority,
    TicketStatus,
    ticketsApi,
} from '@/lib/api/tickets';
import { ISSUE_TYPE_META, JiraIssueModal } from './JiraIssueModal';

interface JiraBoardWorkspaceProps {
    title?: string;
    description?: string;
    defaultMineOnly?: boolean;
    defaultView?: 'board' | 'list';
    initialTicketId?: number | null;
}

const COLUMNS: { key: 'open' | 'in_progress' | 'resolved' | 'closed'; label: string; accent: string }[] = [
    { key: 'open', label: 'To Do', accent: 'border-t-slate-400' },
    { key: 'in_progress', label: 'In Progress', accent: 'border-t-blue-500' },
    { key: 'resolved', label: 'In Review / Resolved', accent: 'border-t-emerald-500' },
    { key: 'closed', label: 'Done', accent: 'border-t-indigo-600' },
];

const PRIORITY_BADGE: Record<TicketPriority, 'neutral' | 'info' | 'warning' | 'error'> = {
    low: 'neutral',
    medium: 'info',
    high: 'warning',
    urgent: 'error',
};

const NEXT_STATUS: Partial<Record<TicketStatus, { status: TicketStatus; label: string }>> = {
    open: { status: 'in_progress', label: 'Start' },
    in_progress: { status: 'resolved', label: 'Resolve' },
    resolved: { status: 'closed', label: 'Close' },
};

const ADMIN_ROLES = new Set(['ADMIN', 'SUPER_ADMIN', 'SUPPORT_ADMIN', 'SITE_ADMIN', 'admin', 'super_admin', 'support_admin', 'site_admin']);

function initials(name?: string | null): string {
    if (!name) return '?';
    return name
        .split(' ')
        .map((p) => p[0])
        .join('')
        .slice(0, 2)
        .toUpperCase();
}

function formatMinutes(total: number): string {
    if (!total) return '0m';
    const h = Math.floor(total / 60);
    const m = total % 60;
    if (h === 0) return `${m}m`;
    return m === 0 ? `${h}h` : `${h}h ${m}m`;
}

export const JiraBoardWorkspace: React.FC<JiraBoardWorkspaceProps> = ({
    title = 'IT Service Desk (Jira)',
    description = 'Agile issue tracking, Kanban workflows, SLA timers, AI auto-triage, and time logs',
    defaultMineOnly = false,
    defaultView = 'board',
    initialTicketId = null,
}) => {
    const { user } = useAuth();
    const canManage = Boolean(user?.role && ADMIN_ROLES.has(user.role));

    const [board, setBoard] = useState<JiraBoardPayload | null>(null);
    const [assignees, setAssignees] = useState<TicketAssignee[]>([]);
    const [loading, setLoading] = useState(true);
    const [viewMode, setViewMode] = useState<'board' | 'list'>(defaultView);

    // Filters
    const [search, setSearch] = useState('');
    const [issueTypeFilter, setIssueTypeFilter] = useState('all');
    const [priorityFilter, setPriorityFilter] = useState('all');
    const [assigneeFilter, setAssigneeFilter] = useState('');
    const [mineOnly, setMineOnly] = useState(defaultMineOnly);

    // Modal state
    const [modalOpen, setModalOpen] = useState(false);
    const [modalMode, setModalMode] = useState<'create' | 'detail'>('create');
    const [selectedTicketId, setSelectedTicketId] = useState<number | null>(initialTicketId);
    const [createColumnStatus, setCreateColumnStatus] = useState<TicketStatus>('open');
    const [draggedId, setDraggedId] = useState<number | null>(null);

    const fetchBoard = useCallback(async () => {
        try {
            const [bRes, aRes] = await Promise.all([
                ticketsApi.getBoard({
                    search: search.trim() || undefined,
                    issueType: issueTypeFilter !== 'all' ? issueTypeFilter : undefined,
                    priority: priorityFilter !== 'all' ? priorityFilter : undefined,
                    assigneeId: assigneeFilter ? Number(assigneeFilter) : undefined,
                    mineOnly,
                }),
                ticketsApi.listAssignees(),
            ]);
            if (bRes?.status) setBoard(bRes.data);
            if (aRes?.status) setAssignees(aRes.data);
        } catch {
            // handled by empty board fallback
        } finally {
            setLoading(false);
        }
    }, [search, issueTypeFilter, priorityFilter, assigneeFilter, mineOnly]);

    useEffect(() => {
        fetchBoard();
    }, [fetchBoard]);

    useEffect(() => {
        if (initialTicketId) {
            setSelectedTicketId(initialTicketId);
            setModalMode('detail');
            setModalOpen(true);
        }
    }, [initialTicketId]);

    useEffect(() => {
        const socket = getSocket('/tickets');
        const refresh = () => fetchBoard();
        socket.on('ticketCreated', refresh);
        socket.on('ticketUpdated', refresh);
        socket.on('ticketCommentAdded', refresh);
        return () => {
            socket.off('ticketCreated', refresh);
            socket.off('ticketUpdated', refresh);
            socket.off('ticketCommentAdded', refresh);
        };
    }, [fetchBoard]);

    const openCreateModal = (status: TicketStatus = 'open') => {
        setCreateColumnStatus(status);
        setSelectedTicketId(null);
        setModalMode('create');
        setModalOpen(true);
    };

    const openDetailModal = (ticketId: number) => {
        setSelectedTicketId(ticketId);
        setModalMode('detail');
        setModalOpen(true);
    };

    const handleQuickTransition = async (issue: JiraIssue, nextStatus: TicketStatus, e?: React.MouseEvent) => {
        if (e) e.stopPropagation();
        await ticketsApi.transitionIssue(issue.id, { status: nextStatus });
        fetchBoard();
    };

    const handleDropOnColumn = async (targetStatus: TicketStatus) => {
        if (!draggedId) return;
        const id = draggedId;
        setDraggedId(null);
        await ticketsApi.transitionIssue(id, { status: targetStatus });
        fetchBoard();
    };

    const summary = board?.summary || {
        total: 0,
        open: 0,
        inProgress: 0,
        resolved: 0,
        closed: 0,
        breached: 0,
        totalMinutesLogged: 0,
    };

    return (
        <div className="space-y-4">
            <PageHeader
                title={title}
                description={description}
                icon={<Ticket className="w-6 h-6" />}
                actions={
                    <div className="flex items-center gap-2">
                        <button
                            type="button"
                            onClick={() => fetchBoard()}
                            className="inline-flex items-center gap-1.5 px-3 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-xs font-semibold text-slate-700 dark:text-slate-200 hover:bg-slate-50"
                        >
                            <RefreshCw className="w-3.5 h-3.5" /> Refresh
                        </button>
                        <button
                            type="button"
                            onClick={() => openCreateModal('open')}
                            className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-blue-600 hover:bg-blue-700 text-white text-xs font-semibold shadow-sm"
                        >
                            <Plus className="w-4 h-4" /> Create Issue
                        </button>
                    </div>
                }
            />

            {/* Compact KPI Strip */}
            <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-6 gap-2.5">
                <div className="p-3 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800">
                    <p className="text-[11px] font-medium text-slate-500">Total Issues</p>
                    <p className="text-xl font-bold text-slate-900 dark:text-white">{summary.total}</p>
                </div>
                <div className="p-3 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800">
                    <p className="text-[11px] font-medium text-slate-500">To Do</p>
                    <p className="text-xl font-bold text-slate-700 dark:text-slate-200">{summary.open}</p>
                </div>
                <div className="p-3 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800">
                    <p className="text-[11px] font-medium text-blue-600">In Progress</p>
                    <p className="text-xl font-bold text-blue-600">{summary.inProgress}</p>
                </div>
                <div className="p-3 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800">
                    <p className="text-[11px] font-medium text-emerald-600">Resolved / Done</p>
                    <p className="text-xl font-bold text-emerald-600">{summary.resolved + summary.closed}</p>
                </div>
                <div className="p-3 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800">
                    <p className="text-[11px] font-medium text-rose-600">SLA Breached</p>
                    <p className="text-xl font-bold text-rose-600">{summary.breached}</p>
                </div>
                <div className="p-3 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800">
                    <p className="text-[11px] font-medium text-indigo-600">Time Logged</p>
                    <p className="text-xl font-bold text-indigo-600">{formatMinutes(summary.totalMinutesLogged)}</p>
                </div>
            </div>

            {/* Jira Filter & View Bar */}
            <div className="flex flex-wrap items-center justify-between gap-2.5 p-3 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800">
                <div className="flex flex-wrap items-center gap-2 flex-1 min-w-[260px]">
                    <div className="relative flex-1 min-w-[200px] max-w-xs">
                        <Search className="w-3.5 h-3.5 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
                        <input
                            type="text"
                            value={search}
                            onChange={(e) => setSearch(e.target.value)}
                            placeholder="Search key (IT-1) or summary..."
                            className="w-full h-9 pl-8 pr-3 rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-xs"
                        />
                    </div>

                    <select
                        value={issueTypeFilter}
                        onChange={(e) => setIssueTypeFilter(e.target.value)}
                        className="h-9 px-2.5 rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-xs"
                    >
                        <option value="all">All Types</option>
                        <option value="incident">Incident</option>
                        <option value="service_request">Service Request</option>
                        <option value="bug">Bug</option>
                        <option value="task">Task</option>
                        <option value="change">Change</option>
                    </select>

                    <select
                        value={priorityFilter}
                        onChange={(e) => setPriorityFilter(e.target.value)}
                        className="h-9 px-2.5 rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-xs"
                    >
                        <option value="all">All Priorities</option>
                        <option value="urgent">Urgent</option>
                        <option value="high">High</option>
                        <option value="medium">Medium</option>
                        <option value="low">Low</option>
                    </select>

                    <select
                        value={assigneeFilter}
                        onChange={(e) => setAssigneeFilter(e.target.value)}
                        className="h-9 px-2.5 rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-xs"
                    >
                        <option value="">All Assignees</option>
                        {assignees.map((u) => (
                            <option key={u.id} value={u.id}>
                                {u.fullName}
                            </option>
                        ))}
                    </select>

                    <button
                        type="button"
                        onClick={() => setMineOnly((v) => !v)}
                        className={`h-9 px-3 rounded-lg text-xs font-semibold border transition-colors ${
                            mineOnly
                                ? 'bg-blue-50 border-blue-300 text-blue-700 dark:bg-blue-950/50 dark:border-blue-700 dark:text-blue-300'
                                : 'border-slate-200 dark:border-slate-700 text-slate-600 dark:text-slate-300'
                        }`}
                    >
                        Only My Issues
                    </button>
                </div>

                <div className="inline-flex items-center p-0.5 rounded-lg bg-slate-100 dark:bg-slate-800 border border-slate-200 dark:border-slate-700">
                    <button
                        type="button"
                        onClick={() => setViewMode('board')}
                        className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-md text-xs font-semibold transition-all ${
                            viewMode === 'board'
                                ? 'bg-white dark:bg-slate-900 text-blue-600 shadow-xs'
                                : 'text-slate-600 dark:text-slate-400'
                        }`}
                    >
                        <Kanban className="w-3.5 h-3.5" /> Board
                    </button>
                    <button
                        type="button"
                        onClick={() => setViewMode('list')}
                        className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-md text-xs font-semibold transition-all ${
                            viewMode === 'list'
                                ? 'bg-white dark:bg-slate-900 text-blue-600 shadow-xs'
                                : 'text-slate-600 dark:text-slate-400'
                        }`}
                    >
                        <LayoutList className="w-3.5 h-3.5" /> Backlog / List
                    </button>
                </div>
            </div>

            {loading ? (
                <div className="p-12 text-center text-sm text-slate-500 bg-white dark:bg-slate-900 rounded-xl border border-slate-200 dark:border-slate-800">
                    Loading Jira Service Board...
                </div>
            ) : viewMode === 'board' ? (
                /* Kanban Board View */
                <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-3.5 items-start">
                    {COLUMNS.map((col) => {
                        const cards = board?.columns?.[col.key] || [];
                        return (
                            <div
                                key={col.key}
                                onDragOver={(e) => e.preventDefault()}
                                onDrop={() => handleDropOnColumn(col.key)}
                                className={`rounded-xl bg-slate-50/90 dark:bg-slate-900/70 border border-slate-200 dark:border-slate-800 border-t-4 ${col.accent} p-2.5 space-y-2.5 min-h-[380px]`}
                            >
                                <div className="flex items-center justify-between px-1">
                                    <div className="flex items-center gap-2">
                                        <span className="text-xs font-bold uppercase tracking-wide text-slate-700 dark:text-slate-200">
                                            {col.label}
                                        </span>
                                        <span className="text-[11px] font-bold px-2 py-0.5 rounded-full bg-slate-200/80 dark:bg-slate-800 text-slate-700 dark:text-slate-300">
                                            {cards.length}
                                        </span>
                                    </div>
                                    <button
                                        type="button"
                                        onClick={() => openCreateModal(col.key)}
                                        title={`Add issue to ${col.label}`}
                                        className="p-1 rounded hover:bg-slate-200 dark:hover:bg-slate-800 text-slate-500"
                                    >
                                        <Plus className="w-3.5 h-3.5" />
                                    </button>
                                </div>

                                <div className="space-y-2">
                                    {cards.map((issue) => {
                                        const typeMeta = ISSUE_TYPE_META[issue.issueType] || ISSUE_TYPE_META.task;
                                        const doneSubs = (issue.checklist || []).filter((c) => c.done).length;
                                        const totalSubs = (issue.checklist || []).length;
                                        const nextStep = NEXT_STATUS[issue.status];

                                        return (
                                            <div
                                                key={issue.id}
                                                draggable
                                                onDragStart={() => setDraggedId(issue.id)}
                                                onClick={() => openDetailModal(issue.id)}
                                                className="group cursor-pointer p-3 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 hover:border-blue-400 hover:shadow-md transition-all space-y-2"
                                            >
                                                <div className="flex items-center justify-between gap-1.5">
                                                    <div className="flex items-center gap-1.5">
                                                        {typeMeta.icon}
                                                        <span className="font-mono text-[11px] font-bold text-slate-500">
                                                            {issue.ticketCode}
                                                        </span>
                                                    </div>
                                                    <div className="flex items-center gap-1">
                                                        {issue.slaState === 'breached' && (
                                                            <AlertTriangle className="w-3.5 h-3.5 text-rose-500" />
                                                        )}
                                                        <Badge variant={PRIORITY_BADGE[issue.priority]} size="sm">
                                                            {issue.priority.toUpperCase()}
                                                        </Badge>
                                                    </div>
                                                </div>

                                                <p className="text-xs font-semibold text-slate-900 dark:text-white line-clamp-2 group-hover:text-blue-600">
                                                    {issue.subject}
                                                </p>

                                                {(issue.epicName || issue.labels.length > 0) && (
                                                    <div className="flex flex-wrap gap-1">
                                                        {issue.epicName && (
                                                            <span className="px-1.5 py-0.5 rounded bg-purple-50 dark:bg-purple-950/40 text-purple-700 dark:text-purple-300 text-[10px] font-semibold">
                                                                {issue.epicName}
                                                            </span>
                                                        )}
                                                        {issue.labels.slice(0, 2).map((lbl) => (
                                                            <span
                                                                key={lbl}
                                                                className="px-1.5 py-0.5 rounded bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300 text-[10px]"
                                                            >
                                                                {lbl}
                                                            </span>
                                                        ))}
                                                    </div>
                                                )}

                                                <div className="flex items-center justify-between pt-1.5 border-t border-slate-100 dark:border-slate-800 text-[11px] text-slate-500">
                                                    <div className="flex items-center gap-2">
                                                        {totalSubs > 0 && (
                                                            <span className="inline-flex items-center gap-0.5">
                                                                <CheckSquare className="w-3 h-3" /> {doneSubs}/{totalSubs}
                                                            </span>
                                                        )}
                                                        {issue.commentCount > 0 && (
                                                            <span className="inline-flex items-center gap-0.5">
                                                                <MessageSquare className="w-3 h-3" /> {issue.commentCount}
                                                            </span>
                                                        )}
                                                        {issue.timeSpentMinutes > 0 && (
                                                            <span className="inline-flex items-center gap-0.5">
                                                                <Clock className="w-3 h-3" /> {formatMinutes(issue.timeSpentMinutes)}
                                                            </span>
                                                        )}
                                                        {issue.storyPoints != null && (
                                                            <span className="px-1.5 py-0.5 rounded-full bg-slate-100 dark:bg-slate-800 font-semibold text-slate-700 dark:text-slate-300">
                                                                {issue.storyPoints} pts
                                                            </span>
                                                        )}
                                                    </div>

                                                    <div className="flex items-center gap-1.5">
                                                        {nextStep && (
                                                            <button
                                                                type="button"
                                                                onClick={(e) => handleQuickTransition(issue, nextStep.status, e)}
                                                                className="inline-flex items-center gap-0.5 px-1.5 py-0.5 rounded bg-blue-50 hover:bg-blue-100 text-blue-700 font-semibold"
                                                            >
                                                                {nextStep.label}
                                                                <ArrowRight className="w-2.5 h-2.5" />
                                                            </button>
                                                        )}
                                                        <span
                                                            title={issue.assigneeName || 'Unassigned'}
                                                            className="w-6 h-6 rounded-full bg-indigo-100 dark:bg-indigo-900/50 text-indigo-700 dark:text-indigo-200 font-bold text-[10px] inline-flex items-center justify-center"
                                                        >
                                                            {issue.assigneeName ? initials(issue.assigneeName) : <User className="w-3 h-3" />}
                                                        </span>
                                                    </div>
                                                </div>
                                            </div>
                                        );
                                    })}
                                    {cards.length === 0 && (
                                        <div className="p-6 text-center text-xs text-slate-400 border border-dashed border-slate-200 dark:border-slate-800 rounded-xl">
                                            Drop issues here or click +
                                        </div>
                                    )}
                                </div>
                            </div>
                        );
                    })}
                </div>
            ) : (
                /* List / Backlog View */
                <div className="rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 overflow-x-auto">
                    <table className="w-full text-left border-collapse text-xs">
                        <thead>
                            <tr className="border-b border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-950/50 text-slate-500 uppercase text-[11px]">
                                <th className="py-2.5 px-3">Type</th>
                                <th className="py-2.5 px-3">Key</th>
                                <th className="py-2.5 px-3">Summary</th>
                                <th className="py-2.5 px-3">Sprint / Epic</th>
                                <th className="py-2.5 px-3">Priority</th>
                                <th className="py-2.5 px-3">Status</th>
                                <th className="py-2.5 px-3">Assignee</th>
                                <th className="py-2.5 px-3">SLA</th>
                                <th className="py-2.5 px-3">Logged</th>
                            </tr>
                        </thead>
                        <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                            {(board?.items || []).map((issue) => {
                                const typeMeta = ISSUE_TYPE_META[issue.issueType] || ISSUE_TYPE_META.task;
                                return (
                                    <tr
                                        key={issue.id}
                                        onClick={() => openDetailModal(issue.id)}
                                        className="cursor-pointer hover:bg-blue-50/40 dark:hover:bg-slate-800/50 transition-colors"
                                    >
                                        <td className="py-2.5 px-3">
                                            <span className="inline-flex items-center gap-1">
                                                {typeMeta.icon}
                                                <span>{typeMeta.label}</span>
                                            </span>
                                        </td>
                                        <td className="py-2.5 px-3 font-mono font-bold text-blue-600">
                                            {issue.ticketCode}
                                        </td>
                                        <td className="py-2.5 px-3 font-semibold text-slate-900 dark:text-white max-w-xs truncate">
                                            {issue.subject}
                                        </td>
                                        <td className="py-2.5 px-3 text-slate-500">
                                            {issue.sprintName || 'Active Sprint'}
                                            {issue.epicName ? ` · ${issue.epicName}` : ''}
                                        </td>
                                        <td className="py-2.5 px-3">
                                            <Badge variant={PRIORITY_BADGE[issue.priority]} size="sm">
                                                {issue.priority.toUpperCase()}
                                            </Badge>
                                        </td>
                                        <td className="py-2.5 px-3" onClick={(e) => e.stopPropagation()}>
                                            <select
                                                value={issue.status}
                                                onChange={(e) =>
                                                    handleQuickTransition(issue, e.target.value as TicketStatus)
                                                }
                                                className="h-7 px-2 rounded border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-[11px] font-semibold"
                                            >
                                                <option value="open">To Do</option>
                                                <option value="in_progress">In Progress</option>
                                                <option value="resolved">Resolved</option>
                                                <option value="closed">Done</option>
                                            </select>
                                        </td>
                                        <td className="py-2.5 px-3 text-slate-600 dark:text-slate-300">
                                            {issue.assigneeName || 'Unassigned'}
                                        </td>
                                        <td className="py-2.5 px-3">
                                            <Badge
                                                variant={
                                                    issue.slaState === 'breached'
                                                        ? 'error'
                                                        : issue.slaState === 'met'
                                                        ? 'success'
                                                        : 'info'
                                                }
                                                size="sm"
                                            >
                                                {issue.slaState.replace('_', ' ')}
                                            </Badge>
                                        </td>
                                        <td className="py-2.5 px-3 text-slate-500">
                                            {formatMinutes(issue.timeSpentMinutes)}
                                        </td>
                                    </tr>
                                );
                            })}
                            {(board?.items || []).length === 0 && (
                                <tr>
                                    <td colSpan={9} className="py-10 text-center text-slate-400">
                                        No issues found. Click Create Issue to start your Jira backlog.
                                    </td>
                                </tr>
                            )}
                        </tbody>
                    </table>
                </div>
            )}

            <div className="flex items-center justify-between text-[11px] text-slate-400 px-1">
                <span className="inline-flex items-center gap-1">
                    <Sparkles className="w-3 h-3 text-indigo-500" /> Drag cards across columns to log workflow transitions automatically.
                </span>
            </div>

            <JiraIssueModal
                isOpen={modalOpen}
                mode={modalMode}
                ticketId={selectedTicketId}
                initialStatus={createColumnStatus}
                assignees={assignees}
                canManage={canManage}
                onClose={() => setModalOpen(false)}
                onSaved={fetchBoard}
            />
        </div>
    );
};
