'use client';

import React, { useEffect, useState } from 'react';
import {
    AlertOctagon,
    Bug,
    CheckCircle2,
    CheckSquare,
    Clock,
    GitPullRequest,
    History,
    MessageSquare,
    Plus,
    Send,
    Sparkles,
    Star,
    Tag,
    Trash2,
    Wrench,
    X,
} from 'lucide-react';
import { Badge } from '@/components/ui/Badge';
import { DynamicCustomFieldsSection } from '@/components/dynamic/DynamicCustomFieldsSection';
import { intelligenceApi } from '@/lib/api/enterprise';
import { customFieldsApi } from '@/lib/api/dynamic';
import {
    ChecklistItem,
    IssueType,
    JiraIssueDetail,
    TicketAssignee,
    TicketCategory,
    TicketPriority,
    TicketStatus,
    ticketsApi,
} from '@/lib/api/tickets';

interface JiraIssueModalProps {
    isOpen: boolean;
    mode: 'create' | 'detail';
    ticketId: number | null;
    initialStatus?: TicketStatus;
    assignees: TicketAssignee[];
    canManage: boolean;
    onClose: () => void;
    onSaved: () => void;
}

export const ISSUE_TYPE_META: Record<
    IssueType,
    { label: string; badge: 'error' | 'info' | 'warning' | 'primary' | 'neutral'; icon: React.ReactNode }
> = {
    incident: { label: 'Incident', badge: 'error', icon: <AlertOctagon className="w-3.5 h-3.5 text-rose-600" /> },
    bug: { label: 'Bug', badge: 'warning', icon: <Bug className="w-3.5 h-3.5 text-amber-600" /> },
    service_request: {
        label: 'Service Request',
        badge: 'info',
        icon: <Wrench className="w-3.5 h-3.5 text-sky-600" />,
    },
    task: { label: 'Task', badge: 'primary', icon: <CheckSquare className="w-3.5 h-3.5 text-blue-600" /> },
    change: { label: 'Change', badge: 'neutral', icon: <GitPullRequest className="w-3.5 h-3.5 text-indigo-600" /> },
};

export const STATUS_OPTIONS: { value: TicketStatus; label: string }[] = [
    { value: 'open', label: 'To Do (Open)' },
    { value: 'in_progress', label: 'In Progress' },
    { value: 'resolved', label: 'Resolved' },
    { value: 'closed', label: 'Done (Closed)' },
    { value: 'cancelled', label: 'Cancelled' },
];

export const PRIORITY_OPTIONS: { value: TicketPriority; label: string }[] = [
    { value: 'low', label: 'Low' },
    { value: 'medium', label: 'Medium' },
    { value: 'high', label: 'High' },
    { value: 'urgent', label: 'Urgent' },
];

export const CATEGORY_OPTIONS: { value: TicketCategory; label: string }[] = [
    { value: 'hardware', label: 'Hardware' },
    { value: 'software', label: 'Software' },
    { value: 'network', label: 'Network' },
    { value: 'email', label: 'Email' },
    { value: 'access', label: 'IAM / Access' },
    { value: 'real_estate', label: 'Facilities' },
    { value: 'other', label: 'Other' },
];

function formatMinutes(total: number): string {
    if (!total) return '0m';
    const h = Math.floor(total / 60);
    const m = total % 60;
    if (h === 0) return `${m}m`;
    return m === 0 ? `${h}h` : `${h}h ${m}m`;
}

export const JiraIssueModal: React.FC<JiraIssueModalProps> = ({
    isOpen,
    mode,
    ticketId,
    initialStatus = 'open',
    assignees,
    canManage,
    onClose,
    onSaved,
}) => {
    const [loading, setLoading] = useState(false);
    const [saving, setSaving] = useState(false);
    const [detail, setDetail] = useState<JiraIssueDetail | null>(null);
    const [error, setError] = useState<string | null>(null);

    // Create / Edit fields
    const [subject, setSubject] = useState('');
    const [description, setDescription] = useState('');
    const [issueType, setIssueType] = useState<IssueType>('task');
    const [projectKey, setProjectKey] = useState('IT');
    const [priority, setPriority] = useState<TicketPriority>('medium');
    const [category, setCategory] = useState<TicketCategory>('other');
    const [storyPoints, setStoryPoints] = useState<string>('3');
    const [sprintName, setSprintName] = useState('Active Sprint');
    const [epicName, setEpicName] = useState('');
    const [labelsInput, setLabelsInput] = useState('');
    const [assignAdminId, setAssignAdminId] = useState<string>('');
    const [checklist, setChecklist] = useState<ChecklistItem[]>([]);
    const [newSubtask, setNewSubtask] = useState('');
    const [customFields, setCustomFields] = useState<Record<string, any>>({});
    const [triageSuggestions, setTriageSuggestions] = useState<string[]>([]);
    const [autoTriageOnCreate, setAutoTriageOnCreate] = useState(false);

    // Detail Activity Tabs
    const [activeTab, setActiveTab] = useState<'comments' | 'worklogs' | 'history'>('comments');
    const [commentText, setCommentText] = useState('');
    const [workMinutes, setWorkMinutes] = useState('30');
    const [workDescription, setWorkDescription] = useState('');
    const [resolutionSummary, setResolutionSummary] = useState('');
    const [csatRating, setCsatRating] = useState<number>(5);
    const [csatFeedback, setCsatFeedback] = useState('');

    useEffect(() => {
        if (!isOpen) return;
        setError(null);
        setTriageSuggestions([]);
        setCommentText('');
        setWorkDescription('');

        if (mode === 'create') {
            setDetail(null);
            setSubject('');
            setDescription('');
            setIssueType('task');
            setProjectKey('IT');
            setPriority('medium');
            setCategory('other');
            setStoryPoints('3');
            setSprintName('Active Sprint');
            setEpicName('');
            setLabelsInput('');
            setAssignAdminId('');
            setChecklist([]);
            setCustomFields({});
            setAutoTriageOnCreate(false);
            return;
        }

        if (mode === 'detail' && ticketId) {
            setLoading(true);
            ticketsApi
                .getIssue(ticketId)
                .then((res) => {
                    const d = res.data;
                    setDetail(d);
                    setSubject(d.subject);
                    setDescription(d.description || '');
                    setIssueType(d.issueType);
                    setProjectKey(d.projectKey || 'IT');
                    setPriority(d.priority);
                    setCategory(d.category);
                    setStoryPoints(d.storyPoints != null ? String(d.storyPoints) : '');
                    setSprintName(d.sprintName || 'Active Sprint');
                    setEpicName(d.epicName || '');
                    setLabelsInput((d.labels || []).join(', '));
                    setAssignAdminId(d.assignAdminId ? String(d.assignAdminId) : '');
                    setChecklist(d.checklist || []);
                    setResolutionSummary(d.resolutionSummary || '');
                    setCsatRating(d.userRating || 5);
                    setCsatFeedback(d.userFeedback || '');
                })
                .catch((err: any) => {
                    setError(err?.response?.data?.message || 'Failed to load issue');
                })
                .finally(() => setLoading(false));
        }
    }, [isOpen, mode, ticketId]);

    if (!isOpen) return null;

    const parseLabels = () =>
        labelsInput
            .split(',')
            .map((l) => l.trim())
            .filter(Boolean);

    const handleRunAiTriage = async () => {
        if (!subject.trim()) {
            setError('Enter an issue summary before running AI Auto-Triage.');
            return;
        }
        try {
            const res = await intelligenceApi.triageTicket(subject, description);
            const t = res?.data;
            if (t?.recommendedCategory) {
                setCategory(t.recommendedCategory.toLowerCase() as TicketCategory);
            }
            if (t?.recommendedPriority) {
                setPriority(t.recommendedPriority.toLowerCase() as TicketPriority);
            }
            setTriageSuggestions(t?.suggestedActions || []);
        } catch {
            setError('AI triage service unavailable');
        }
    };

    const handleCreateSubmit = async (e: React.FormEvent) => {
        e.preventDefault();
        if (!subject.trim()) {
            setError('Issue summary is required.');
            return;
        }
        setSaving(true);
        setError(null);
        try {
            const res = await ticketsApi.createIssue({
                subject: subject.trim(),
                description: description.trim() || undefined,
                issueType,
                projectKey: projectKey || 'IT',
                priority,
                category,
                storyPoints: storyPoints ? Number(storyPoints) : null,
                labels: parseLabels(),
                sprintName: sprintName.trim() || 'Active Sprint',
                epicName: epicName.trim() || undefined,
                assignAdminId: assignAdminId ? Number(assignAdminId) : undefined,
                checklist,
                customFields,
                autoTriage: autoTriageOnCreate,
            });
            if (initialStatus !== 'open' && res?.data?.id) {
                await ticketsApi.transitionIssue(res.data.id, { status: initialStatus });
            }
            onSaved();
            onClose();
        } catch (err: any) {
            setError(err?.response?.data?.message || 'Could not create issue');
        } finally {
            setSaving(false);
        }
    };

    const reloadDetail = async (id: number) => {
        const res = await ticketsApi.getIssue(id);
        setDetail(res.data);
        setChecklist(res.data.checklist || []);
    };

    const handleSaveDetailFields = async () => {
        if (!detail) return;
        setSaving(true);
        setError(null);
        try {
            await ticketsApi.updateIssue(detail.id, {
                subject: subject.trim(),
                description,
                issueType,
                priority,
                category,
                storyPoints: storyPoints ? Number(storyPoints) : null,
                sprintName: sprintName.trim() || null,
                epicName: epicName.trim() || null,
                labels: parseLabels(),
                assignAdminId: assignAdminId ? Number(assignAdminId) : 0,
                checklist,
                resolutionSummary: resolutionSummary.trim() || undefined,
            });
            if (Object.keys(customFields).length > 0) {
                await customFieldsApi.upsertValues('tickets', detail.id, customFields);
            }
            await reloadDetail(detail.id);
            onSaved();
        } catch (err: any) {
            setError(err?.response?.data?.message || 'Failed to save updates');
        } finally {
            setSaving(false);
        }
    };

    const handleTransition = async (nextStatus: TicketStatus) => {
        if (!detail) return;
        setSaving(true);
        try {
            await ticketsApi.transitionIssue(detail.id, {
                status: nextStatus,
                resolutionSummary: resolutionSummary.trim() || undefined,
            });
            await reloadDetail(detail.id);
            onSaved();
        } catch (err: any) {
            setError(err?.response?.data?.message || 'Failed to transition status');
        } finally {
            setSaving(false);
        }
    };

    const handleAddSubtask = async () => {
        if (!newSubtask.trim()) return;
        const next = [
            ...checklist,
            { id: `sub-${Date.now()}`, title: newSubtask.trim(), done: false },
        ];
        setChecklist(next);
        setNewSubtask('');
        if (mode === 'detail' && detail) {
            await ticketsApi.updateIssue(detail.id, { checklist: next });
            await reloadDetail(detail.id);
            onSaved();
        }
    };

    const handleToggleSubtask = async (subId: string) => {
        const next = checklist.map((c) => (c.id === subId ? { ...c, done: !c.done } : c));
        setChecklist(next);
        if (mode === 'detail' && detail) {
            await ticketsApi.updateIssue(detail.id, { checklist: next });
            await reloadDetail(detail.id);
        }
    };

    const handleAddComment = async (e: React.FormEvent) => {
        e.preventDefault();
        if (!detail || !commentText.trim()) return;
        await ticketsApi.addComment(detail.id, commentText.trim());
        setCommentText('');
        await reloadDetail(detail.id);
        onSaved();
    };

    const handleAddWorkLog = async (e: React.FormEvent) => {
        e.preventDefault();
        if (!detail || !Number(workMinutes)) return;
        await ticketsApi.addWorkLog(detail.id, {
            timeSpentMinutes: Number(workMinutes),
            description: workDescription.trim() || undefined,
        });
        setWorkDescription('');
        await reloadDetail(detail.id);
        onSaved();
    };

    const handleSubmitCsat = async () => {
        if (!detail) return;
        await ticketsApi.rateIssue(detail.id, {
            rating: csatRating,
            feedback: csatFeedback.trim() || undefined,
        });
        await reloadDetail(detail.id);
    };

    const handleDelete = async () => {
        if (!detail) return;
        await ticketsApi.deleteIssue(detail.id);
        onSaved();
        onClose();
    };

    const slaVariant =
        detail?.slaState === 'breached'
            ? 'error'
            : detail?.slaState === 'at_risk'
            ? 'warning'
            : detail?.slaState === 'met'
            ? 'success'
            : 'info';

    return (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 backdrop-blur-xs p-3 sm:p-6">
            <div className="relative w-full max-w-5xl max-h-[92vh] flex flex-col bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-700 rounded-2xl shadow-2xl overflow-hidden">
                {/* Header */}
                <div className="flex items-center justify-between px-5 py-3.5 border-b border-slate-200 dark:border-slate-800 bg-slate-50/80 dark:bg-slate-950/60">
                    <div className="flex items-center gap-2.5 min-w-0">
                        {ISSUE_TYPE_META[issueType]?.icon}
                        <span className="font-mono text-xs font-bold px-2 py-0.5 rounded bg-blue-100 text-blue-800 dark:bg-blue-900/40 dark:text-blue-300">
                            {mode === 'detail' && detail ? detail.ticketCode : `${projectKey}-NEW`}
                        </span>
                        {detail?.epicName && (
                            <span className="text-xs text-slate-500 truncate">/ {detail.epicName}</span>
                        )}
                        <h2 className="text-sm sm:text-base font-semibold text-slate-900 dark:text-white truncate">
                            {mode === 'create' ? 'Create Jira Issue' : detail?.subject || 'Issue Details'}
                        </h2>
                    </div>
                    <div className="flex items-center gap-2">
                        {mode === 'detail' && detail && canManage && (
                            <button
                                type="button"
                                onClick={handleDelete}
                                title="Delete issue"
                                className="p-1.5 rounded-lg text-slate-500 hover:text-rose-600 hover:bg-rose-50 dark:hover:bg-rose-950/30 transition-colors"
                            >
                                <Trash2 className="w-4 h-4" />
                            </button>
                        )}
                        <button
                            type="button"
                            onClick={onClose}
                            className="p-1.5 rounded-lg text-slate-500 hover:text-slate-800 dark:hover:text-white hover:bg-slate-200/70 dark:hover:bg-slate-800 transition-colors"
                        >
                            <X className="w-4 h-4" />
                        </button>
                    </div>
                </div>

                {error && (
                    <div className="mx-5 mt-3 px-3 py-2 text-xs font-medium rounded-lg bg-rose-50 border border-rose-200 text-rose-700">
                        {error}
                    </div>
                )}

                {loading ? (
                    <div className="p-12 text-center text-sm text-slate-500">Loading issue workspace...</div>
                ) : mode === 'create' ? (
                    <form onSubmit={handleCreateSubmit} className="overflow-y-auto p-5 space-y-4">
                        <div className="grid grid-cols-1 sm:grid-cols-4 gap-3">
                            <div>
                                <label className="block text-xs font-semibold text-slate-600 dark:text-slate-300 mb-1">
                                    Project Key
                                </label>
                                <select
                                    value={projectKey}
                                    onChange={(e) => setProjectKey(e.target.value)}
                                    className="w-full h-10 px-3 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 text-sm"
                                >
                                    <option value="IT">IT — Service Desk</option>
                                    <option value="SEC">SEC — Security</option>
                                    <option value="OPS">OPS — Infrastructure</option>
                                    <option value="HR">HR — Onboarding</option>
                                </select>
                            </div>
                            <div>
                                <label className="block text-xs font-semibold text-slate-600 dark:text-slate-300 mb-1">
                                    Issue Type
                                </label>
                                <select
                                    value={issueType}
                                    onChange={(e) => setIssueType(e.target.value as IssueType)}
                                    className="w-full h-10 px-3 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 text-sm"
                                >
                                    {Object.entries(ISSUE_TYPE_META).map(([k, v]) => (
                                        <option key={k} value={k}>
                                            {v.label}
                                        </option>
                                    ))}
                                </select>
                            </div>
                            <div>
                                <label className="block text-xs font-semibold text-slate-600 dark:text-slate-300 mb-1">
                                    Priority
                                </label>
                                <select
                                    value={priority}
                                    onChange={(e) => setPriority(e.target.value as TicketPriority)}
                                    className="w-full h-10 px-3 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 text-sm"
                                >
                                    {PRIORITY_OPTIONS.map((p) => (
                                        <option key={p.value} value={p.value}>
                                            {p.label}
                                        </option>
                                    ))}
                                </select>
                            </div>
                            <div>
                                <label className="block text-xs font-semibold text-slate-600 dark:text-slate-300 mb-1">
                                    Category
                                </label>
                                <select
                                    value={category}
                                    onChange={(e) => setCategory(e.target.value as TicketCategory)}
                                    className="w-full h-10 px-3 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 text-sm"
                                >
                                    {CATEGORY_OPTIONS.map((c) => (
                                        <option key={c.value} value={c.value}>
                                            {c.label}
                                        </option>
                                    ))}
                                </select>
                            </div>
                        </div>

                        <div>
                            <div className="flex items-center justify-between mb-1">
                                <label className="text-xs font-semibold text-slate-600 dark:text-slate-300">
                                    Summary *
                                </label>
                                <button
                                    type="button"
                                    onClick={handleRunAiTriage}
                                    className="inline-flex items-center gap-1 text-xs font-semibold text-indigo-600 hover:text-indigo-700"
                                >
                                    <Sparkles className="w-3.5 h-3.5" />
                                    AI Auto-Triage
                                </button>
                            </div>
                            <input
                                type="text"
                                required
                                value={subject}
                                onChange={(e) => setSubject(e.target.value)}
                                placeholder="Short, clear issue summary (e.g., VPN gateway failing for remote engineers)"
                                className="w-full h-10 px-3 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 text-sm"
                            />
                        </div>

                        {triageSuggestions.length > 0 && (
                            <div className="p-3 rounded-xl bg-indigo-50 dark:bg-indigo-950/30 border border-indigo-200 dark:border-indigo-800 text-xs text-indigo-900 dark:text-indigo-200 space-y-1">
                                <p className="font-semibold flex items-center gap-1">
                                    <Sparkles className="w-3.5 h-3.5" /> AI Recommended Actions:
                                </p>
                                <ul className="list-disc pl-5 space-y-0.5">
                                    {triageSuggestions.map((s, idx) => (
                                        <li key={idx}>{s}</li>
                                    ))}
                                </ul>
                            </div>
                        )}

                        <div>
                            <label className="block text-xs font-semibold text-slate-600 dark:text-slate-300 mb-1">
                                Description
                            </label>
                            <textarea
                                rows={3}
                                value={description}
                                onChange={(e) => setDescription(e.target.value)}
                                placeholder="Steps to reproduce, affected systems, or business impact..."
                                className="w-full p-3 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 text-sm"
                            />
                        </div>

                        <div className="grid grid-cols-1 sm:grid-cols-4 gap-3">
                            <div>
                                <label className="block text-xs font-semibold text-slate-600 dark:text-slate-300 mb-1">
                                    Assignee
                                </label>
                                <select
                                    value={assignAdminId}
                                    onChange={(e) => setAssignAdminId(e.target.value)}
                                    className="w-full h-10 px-3 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 text-sm"
                                >
                                    <option value="">Unassigned</option>
                                    {assignees.map((u) => (
                                        <option key={u.id} value={u.id}>
                                            {u.fullName}
                                        </option>
                                    ))}
                                </select>
                            </div>
                            <div>
                                <label className="block text-xs font-semibold text-slate-600 dark:text-slate-300 mb-1">
                                    Story Points
                                </label>
                                <input
                                    type="number"
                                    min={0}
                                    max={100}
                                    value={storyPoints}
                                    onChange={(e) => setStoryPoints(e.target.value)}
                                    className="w-full h-10 px-3 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 text-sm"
                                />
                            </div>
                            <div>
                                <label className="block text-xs font-semibold text-slate-600 dark:text-slate-300 mb-1">
                                    Sprint
                                </label>
                                <input
                                    type="text"
                                    value={sprintName}
                                    onChange={(e) => setSprintName(e.target.value)}
                                    className="w-full h-10 px-3 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 text-sm"
                                />
                            </div>
                            <div>
                                <label className="block text-xs font-semibold text-slate-600 dark:text-slate-300 mb-1">
                                    Labels (comma separated)
                                </label>
                                <input
                                    type="text"
                                    value={labelsInput}
                                    onChange={(e) => setLabelsInput(e.target.value)}
                                    placeholder="vpn, urgent, remote"
                                    className="w-full h-10 px-3 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 text-sm"
                                />
                            </div>
                        </div>

                        {/* Subtasks / Checklist */}
                        <div className="p-3 rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50/70 dark:bg-slate-950/30 space-y-2">
                            <p className="text-xs font-semibold text-slate-700 dark:text-slate-300">
                                Subtasks / Checklist
                            </p>
                            <div className="flex gap-2">
                                <input
                                    type="text"
                                    value={newSubtask}
                                    onChange={(e) => setNewSubtask(e.target.value)}
                                    placeholder="Add a subtask..."
                                    className="flex-1 h-9 px-3 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 text-xs"
                                />
                                <button
                                    type="button"
                                    onClick={handleAddSubtask}
                                    className="px-3 h-9 rounded-lg bg-slate-200 hover:bg-slate-300 dark:bg-slate-700 text-xs font-semibold"
                                >
                                    Add
                                </button>
                            </div>
                            {checklist.map((c) => (
                                <div key={c.id} className="flex items-center justify-between text-xs px-2 py-1 bg-white dark:bg-slate-800 rounded">
                                    <span>{c.title}</span>
                                    <button
                                        type="button"
                                        onClick={() => setChecklist(checklist.filter((x) => x.id !== c.id))}
                                        className="text-rose-500 hover:text-rose-700"
                                    >
                                        Remove
                                    </button>
                                </div>
                            ))}
                        </div>

                        <DynamicCustomFieldsSection
                            entityType="tickets"
                            values={customFields}
                            onChange={setCustomFields}
                        />

                        <div className="flex items-center justify-between pt-2 border-t border-slate-200 dark:border-slate-800">
                            <label className="inline-flex items-center gap-2 text-xs text-slate-600 dark:text-slate-300">
                                <input
                                    type="checkbox"
                                    checked={autoTriageOnCreate}
                                    onChange={(e) => setAutoTriageOnCreate(e.target.checked)}
                                />
                                Apply AI auto-triage notes on creation
                            </label>
                            <div className="flex items-center gap-2">
                                <button
                                    type="button"
                                    onClick={onClose}
                                    className="px-4 py-2 rounded-lg text-xs font-semibold border border-slate-300 dark:border-slate-700"
                                >
                                    Cancel
                                </button>
                                <button
                                    type="submit"
                                    disabled={saving}
                                    className="px-4 py-2 rounded-lg text-xs font-semibold bg-blue-600 hover:bg-blue-700 text-white disabled:opacity-50"
                                >
                                    {saving ? 'Creating...' : 'Create Issue'}
                                </button>
                            </div>
                        </div>
                    </form>
                ) : detail ? (
                    <div className="flex-1 overflow-y-auto grid grid-cols-1 lg:grid-cols-3 divide-y lg:divide-y-0 lg:divide-x divide-slate-200 dark:divide-slate-800">
                        {/* Left 2 Columns: Summary, Description, Checklist, Resolution, Activity */}
                        <div className="lg:col-span-2 p-5 space-y-5 overflow-y-auto">
                            <div>
                                <input
                                    type="text"
                                    value={subject}
                                    onChange={(e) => setSubject(e.target.value)}
                                    className="w-full text-lg font-bold text-slate-900 dark:text-white bg-transparent border-b border-transparent focus:border-blue-500 focus:outline-none pb-1"
                                />
                                <p className="text-xs text-slate-500 mt-1">
                                    Reported by <span className="font-medium text-slate-700 dark:text-slate-300">{detail.reporterName}</span> · Created {new Date(detail.createdAt).toLocaleString()}
                                </p>
                            </div>

                            <div>
                                <label className="block text-xs font-semibold uppercase tracking-wide text-slate-500 mb-1.5">
                                    Description
                                </label>
                                <textarea
                                    rows={4}
                                    value={description}
                                    onChange={(e) => setDescription(e.target.value)}
                                    placeholder="Add a detailed description..."
                                    className="w-full p-3 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800/60 text-sm"
                                />
                            </div>

                            {/* Checklist / Subtasks */}
                            <div className="space-y-2">
                                <div className="flex items-center justify-between">
                                    <label className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                                        Subtasks ({checklist.filter((c) => c.done).length}/{checklist.length})
                                    </label>
                                </div>
                                {checklist.length > 0 && (
                                    <div className="h-1.5 w-full rounded-full bg-slate-100 dark:bg-slate-800 overflow-hidden">
                                        <div
                                            className="h-full bg-emerald-500 transition-all"
                                            style={{
                                                width: `${Math.round(
                                                    (checklist.filter((c) => c.done).length / checklist.length) * 100
                                                )}%`,
                                            }}
                                        />
                                    </div>
                                )}
                                <div className="space-y-1.5">
                                    {checklist.map((item) => (
                                        <label
                                            key={item.id}
                                            className="flex items-center gap-2.5 p-2 rounded-lg border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900/60 text-xs cursor-pointer"
                                        >
                                            <input
                                                type="checkbox"
                                                checked={item.done}
                                                onChange={() => handleToggleSubtask(item.id)}
                                            />
                                            <span className={item.done ? 'line-through text-slate-400' : 'text-slate-800 dark:text-slate-200'}>
                                                {item.title}
                                            </span>
                                        </label>
                                    ))}
                                </div>
                                <div className="flex gap-2">
                                    <input
                                        type="text"
                                        value={newSubtask}
                                        onChange={(e) => setNewSubtask(e.target.value)}
                                        placeholder="Add subtask..."
                                        className="flex-1 h-9 px-3 rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-xs"
                                    />
                                    <button
                                        type="button"
                                        onClick={handleAddSubtask}
                                        className="px-3 h-9 rounded-lg bg-slate-100 hover:bg-slate-200 dark:bg-slate-800 text-xs font-semibold inline-flex items-center gap-1"
                                    >
                                        <Plus className="w-3.5 h-3.5" /> Add
                                    </button>
                                </div>
                            </div>

                            <DynamicCustomFieldsSection
                                entityType="tickets"
                                recordId={detail.id}
                                values={customFields}
                                onChange={setCustomFields}
                            />

                            {/* Resolution & CSAT */}
                            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 pt-2 border-t border-slate-200 dark:border-slate-800">
                                <div>
                                    <label className="block text-xs font-semibold uppercase tracking-wide text-slate-500 mb-1">
                                        Resolution Summary
                                    </label>
                                    <input
                                        type="text"
                                        value={resolutionSummary}
                                        onChange={(e) => setResolutionSummary(e.target.value)}
                                        placeholder="Root fix or resolution note"
                                        className="w-full h-9 px-3 rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-xs"
                                    />
                                </div>
                                <div>
                                    <label className="block text-xs font-semibold uppercase tracking-wide text-slate-500 mb-1">
                                        CSAT Survey ({detail.userRating ? `${detail.userRating}/5` : 'Not rated'})
                                    </label>
                                    <div className="flex items-center gap-1.5">
                                        {[1, 2, 3, 4, 5].map((star) => (
                                            <button
                                                key={star}
                                                type="button"
                                                onClick={() => setCsatRating(star)}
                                                className="p-0.5"
                                            >
                                                <Star
                                                    className={`w-4 h-4 ${
                                                        star <= csatRating
                                                            ? 'fill-amber-400 text-amber-400'
                                                            : 'text-slate-300'
                                                    }`}
                                                />
                                            </button>
                                        ))}
                                        <button
                                            type="button"
                                            onClick={handleSubmitCsat}
                                            className="ml-2 px-2.5 py-1 rounded bg-amber-100 hover:bg-amber-200 text-amber-800 text-[11px] font-semibold"
                                        >
                                            Save CSAT
                                        </button>
                                    </div>
                                </div>
                            </div>

                            {/* Activity Section: Comments / Work Logs / Status History */}
                            <div className="pt-3 border-t border-slate-200 dark:border-slate-800 space-y-3">
                                <div className="flex items-center gap-2 border-b border-slate-200 dark:border-slate-800 pb-2">
                                    <button
                                        type="button"
                                        onClick={() => setActiveTab('comments')}
                                        className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold ${
                                            activeTab === 'comments'
                                                ? 'bg-blue-50 text-blue-700 dark:bg-blue-950/50 dark:text-blue-300'
                                                : 'text-slate-600 hover:bg-slate-100 dark:hover:bg-slate-800'
                                        }`}
                                    >
                                        <MessageSquare className="w-3.5 h-3.5" />
                                        Comments ({detail.comments.length})
                                    </button>
                                    <button
                                        type="button"
                                        onClick={() => setActiveTab('worklogs')}
                                        className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold ${
                                            activeTab === 'worklogs'
                                                ? 'bg-blue-50 text-blue-700 dark:bg-blue-950/50 dark:text-blue-300'
                                                : 'text-slate-600 hover:bg-slate-100 dark:hover:bg-slate-800'
                                        }`}
                                    >
                                        <Clock className="w-3.5 h-3.5" />
                                        Work Log ({formatMinutes(detail.timeSpentMinutes)})
                                    </button>
                                    <button
                                        type="button"
                                        onClick={() => setActiveTab('history')}
                                        className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold ${
                                            activeTab === 'history'
                                                ? 'bg-blue-50 text-blue-700 dark:bg-blue-950/50 dark:text-blue-300'
                                                : 'text-slate-600 hover:bg-slate-100 dark:hover:bg-slate-800'
                                        }`}
                                    >
                                        <History className="w-3.5 h-3.5" />
                                        History ({detail.statusHistory.length})
                                    </button>
                                </div>

                                {activeTab === 'comments' && (
                                    <div className="space-y-3">
                                        <form onSubmit={handleAddComment} className="flex gap-2">
                                            <input
                                                type="text"
                                                value={commentText}
                                                onChange={(e) => setCommentText(e.target.value)}
                                                placeholder="Add a comment or update..."
                                                className="flex-1 h-9 px-3 rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-xs"
                                            />
                                            <button
                                                type="submit"
                                                className="px-3 h-9 rounded-lg bg-blue-600 hover:bg-blue-700 text-white text-xs font-semibold inline-flex items-center gap-1"
                                            >
                                                <Send className="w-3.5 h-3.5" /> Post
                                            </button>
                                        </form>
                                        <div className="space-y-2 max-h-52 overflow-y-auto">
                                            {detail.comments.map((c) => (
                                                <div
                                                    key={c.id}
                                                    className="p-2.5 rounded-lg bg-slate-50 dark:bg-slate-800/60 border border-slate-200/70 dark:border-slate-800 text-xs"
                                                >
                                                    <div className="flex items-center justify-between mb-1">
                                                        <span className="font-semibold text-slate-800 dark:text-slate-200">
                                                            {c.authorName}
                                                        </span>
                                                        <span className="text-[11px] text-slate-400">
                                                            {new Date(c.createdAt).toLocaleString()}
                                                        </span>
                                                    </div>
                                                    <p className="whitespace-pre-wrap text-slate-700 dark:text-slate-300">
                                                        {c.comment}
                                                    </p>
                                                </div>
                                            ))}
                                            {detail.comments.length === 0 && (
                                                <p className="text-xs text-slate-400">No comments yet.</p>
                                            )}
                                        </div>
                                    </div>
                                )}

                                {activeTab === 'worklogs' && (
                                    <div className="space-y-3">
                                        <form onSubmit={handleAddWorkLog} className="grid grid-cols-1 sm:grid-cols-4 gap-2">
                                            <input
                                                type="number"
                                                min={1}
                                                value={workMinutes}
                                                onChange={(e) => setWorkMinutes(e.target.value)}
                                                placeholder="Minutes"
                                                className="h-9 px-3 rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-xs"
                                            />
                                            <input
                                                type="text"
                                                value={workDescription}
                                                onChange={(e) => setWorkDescription(e.target.value)}
                                                placeholder="Work description..."
                                                className="sm:col-span-2 h-9 px-3 rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-xs"
                                            />
                                            <button
                                                type="submit"
                                                className="h-9 px-3 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-semibold"
                                            >
                                                Log Time
                                            </button>
                                        </form>
                                        <div className="space-y-2 max-h-48 overflow-y-auto">
                                            {detail.workLogs.map((w) => (
                                                <div
                                                    key={w.id}
                                                    className="flex items-center justify-between p-2.5 rounded-lg bg-slate-50 dark:bg-slate-800/60 border border-slate-200/70 dark:border-slate-800 text-xs"
                                                >
                                                    <div>
                                                        <span className="font-semibold">{w.technicianName}</span>{' '}
                                                        logged <Badge variant="info" size="sm">{formatMinutes(w.timeSpentMinutes)}</Badge>
                                                        {w.description && (
                                                            <p className="text-slate-600 dark:text-slate-400 mt-0.5">{w.description}</p>
                                                        )}
                                                    </div>
                                                    <span className="text-[11px] text-slate-400">
                                                        {new Date(w.createdAt).toLocaleString()}
                                                    </span>
                                                </div>
                                            ))}
                                            {detail.workLogs.length === 0 && (
                                                <p className="text-xs text-slate-400">No work logs recorded.</p>
                                            )}
                                        </div>
                                    </div>
                                )}

                                {activeTab === 'history' && (
                                    <div className="space-y-2 max-h-52 overflow-y-auto">
                                        {detail.statusHistory.map((h) => (
                                            <div
                                                key={h.id}
                                                className="flex items-center justify-between p-2 rounded-lg bg-slate-50 dark:bg-slate-800/60 text-xs"
                                            >
                                                <div>
                                                    <span className="font-semibold">{h.changedByName}</span> moved{' '}
                                                    <span className="font-mono">{h.oldStatus || 'new'}</span> →{' '}
                                                    <span className="font-mono font-semibold text-blue-600">
                                                        {h.newStatus}
                                                    </span>
                                                </div>
                                                <span className="text-[11px] text-slate-400">
                                                    {new Date(h.changedAt).toLocaleString()}
                                                </span>
                                            </div>
                                        ))}
                                    </div>
                                )}
                            </div>
                        </div>

                        {/* Right Sidebar: Jira Details & Status Transitions */}
                        <div className="p-5 bg-slate-50/60 dark:bg-slate-950/40 space-y-4">
                            <div>
                                <label className="block text-[11px] font-semibold uppercase tracking-wide text-slate-500 mb-1">
                                    Workflow Status
                                </label>
                                <select
                                    value={detail.status}
                                    onChange={(e) => handleTransition(e.target.value as TicketStatus)}
                                    disabled={saving}
                                    className="w-full h-10 px-3 rounded-lg border border-blue-300 dark:border-blue-700 bg-blue-50/70 dark:bg-blue-950/40 font-semibold text-xs text-blue-900 dark:text-blue-200"
                                >
                                    {STATUS_OPTIONS.map((s) => (
                                        <option key={s.value} value={s.value}>
                                            {s.label}
                                        </option>
                                    ))}
                                </select>
                            </div>

                            <div className="flex items-center justify-between p-2.5 rounded-lg bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 text-xs">
                                <span className="font-medium text-slate-600 dark:text-slate-400">SLA Status</span>
                                <Badge variant={slaVariant} size="sm">
                                    {detail.slaState.replace('_', ' ').toUpperCase()}
                                </Badge>
                            </div>

                            <div className="space-y-3 text-xs">
                                <div>
                                    <label className="block font-semibold text-slate-600 dark:text-slate-400 mb-1">
                                        Assignee
                                    </label>
                                    <select
                                        value={assignAdminId}
                                        onChange={(e) => setAssignAdminId(e.target.value)}
                                        className="w-full h-9 px-2.5 rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800"
                                    >
                                        <option value="">Unassigned</option>
                                        {assignees.map((u) => (
                                            <option key={u.id} value={u.id}>
                                                {u.fullName}
                                            </option>
                                        ))}
                                    </select>
                                </div>

                                <div className="grid grid-cols-2 gap-2">
                                    <div>
                                        <label className="block font-semibold text-slate-600 dark:text-slate-400 mb-1">
                                            Issue Type
                                        </label>
                                        <select
                                            value={issueType}
                                            onChange={(e) => setIssueType(e.target.value as IssueType)}
                                            className="w-full h-9 px-2 rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800"
                                        >
                                            {Object.entries(ISSUE_TYPE_META).map(([k, v]) => (
                                                <option key={k} value={k}>
                                                    {v.label}
                                                </option>
                                            ))}
                                        </select>
                                    </div>
                                    <div>
                                        <label className="block font-semibold text-slate-600 dark:text-slate-400 mb-1">
                                            Priority
                                        </label>
                                        <select
                                            value={priority}
                                            onChange={(e) => setPriority(e.target.value as TicketPriority)}
                                            className="w-full h-9 px-2 rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800"
                                        >
                                            {PRIORITY_OPTIONS.map((p) => (
                                                <option key={p.value} value={p.value}>
                                                    {p.label}
                                                </option>
                                            ))}
                                        </select>
                                    </div>
                                </div>

                                <div className="grid grid-cols-2 gap-2">
                                    <div>
                                        <label className="block font-semibold text-slate-600 dark:text-slate-400 mb-1">
                                            Category
                                        </label>
                                        <select
                                            value={category}
                                            onChange={(e) => setCategory(e.target.value as TicketCategory)}
                                            className="w-full h-9 px-2 rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800"
                                        >
                                            {CATEGORY_OPTIONS.map((c) => (
                                                <option key={c.value} value={c.value}>
                                                    {c.label}
                                                </option>
                                            ))}
                                        </select>
                                    </div>
                                    <div>
                                        <label className="block font-semibold text-slate-600 dark:text-slate-400 mb-1">
                                            Story Points
                                        </label>
                                        <input
                                            type="number"
                                            min={0}
                                            max={100}
                                            value={storyPoints}
                                            onChange={(e) => setStoryPoints(e.target.value)}
                                            className="w-full h-9 px-2.5 rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800"
                                        />
                                    </div>
                                </div>

                                <div>
                                    <label className="block font-semibold text-slate-600 dark:text-slate-400 mb-1">
                                        Sprint
                                    </label>
                                    <input
                                        type="text"
                                        value={sprintName}
                                        onChange={(e) => setSprintName(e.target.value)}
                                        className="w-full h-9 px-2.5 rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800"
                                    />
                                </div>

                                <div>
                                    <label className="block font-semibold text-slate-600 dark:text-slate-400 mb-1">
                                        Epic
                                    </label>
                                    <input
                                        type="text"
                                        value={epicName}
                                        onChange={(e) => setEpicName(e.target.value)}
                                        placeholder="e.g. Zero Trust Rollout"
                                        className="w-full h-9 px-2.5 rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800"
                                    />
                                </div>

                                <div>
                                    <label className="flex items-center gap-1 font-semibold text-slate-600 dark:text-slate-400 mb-1">
                                        <Tag className="w-3 h-3" /> Labels
                                    </label>
                                    <input
                                        type="text"
                                        value={labelsInput}
                                        onChange={(e) => setLabelsInput(e.target.value)}
                                        placeholder="vpn, security"
                                        className="w-full h-9 px-2.5 rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800"
                                    />
                                </div>
                            </div>

                            <button
                                type="button"
                                onClick={handleSaveDetailFields}
                                disabled={saving}
                                className="w-full py-2.5 rounded-lg bg-blue-600 hover:bg-blue-700 text-white text-xs font-semibold inline-flex items-center justify-center gap-1.5 disabled:opacity-50"
                            >
                                <CheckCircle2 className="w-4 h-4" />
                                {saving ? 'Saving Changes...' : 'Save Issue Updates'}
                            </button>
                        </div>
                    </div>
                ) : null}
            </div>
        </div>
    );
};
