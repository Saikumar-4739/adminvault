'use client';

import React, { useCallback, useEffect, useState } from 'react';
import {
    Activity,
    Search,
    RefreshCw,
    Radio,
    PauseCircle,
    PlayCircle,
    Clock,
    Layers,
    Shield,
    Eye,
} from 'lucide-react';
import { RouteGuard } from '@/components/auth/RouteGuard';
import { PageHeader } from '@/components/ui/PageHeader';
import { Card } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';
import { Badge } from '@/components/ui/Badge';
import { Modal } from '@/components/ui/Modal';
import { UserRoleEnum } from '@bosvault/shared-models';
import { AlertMessages } from '@/lib/utils/AlertMessages';
import { getSocket } from '@/lib/socket';
import { AuditLogItem, auditLogsApi } from '@/lib/api/dynamic';

export default function ActivityLogsPage() {
    const [logs, setLogs] = useState<AuditLogItem[]>([]);
    const [total, setTotal] = useState(0);
    const [stats, setStats] = useState<{
        total: number;
        last24h: number;
        byModule: { module: string; count: number }[];
        byAction: { action: string; count: number }[];
    } | null>(null);
    const [moduleFilter, setModuleFilter] = useState('');
    const [searchQuery, setSearchQuery] = useState('');
    const [loading, setLoading] = useState(true);
    const [liveStreaming, setLiveStreaming] = useState(true);
    const [selectedLog, setSelectedLog] = useState<AuditLogItem | null>(null);

    const loadData = useCallback(async () => {
        setLoading(true);
        try {
            const [logsRes, statsRes] = await Promise.all([
                auditLogsApi.list({
                    module: moduleFilter || undefined,
                    search: searchQuery || undefined,
                    limit: 50,
                    offset: 0,
                }),
                auditLogsApi.stats(),
            ]);
            if (logsRes?.status && logsRes.data) {
                setLogs(logsRes.data.items || []);
                setTotal(logsRes.data.total || 0);
            }
            if (statsRes?.status && statsRes.data) {
                setStats(statsRes.data);
            }
        } catch (err: any) {
            AlertMessages.getErrorMessage(err?.message || 'Failed to load audit logs');
        } finally {
            setLoading(false);
        }
    }, [moduleFilter, searchQuery]);

    useEffect(() => {
        loadData();
    }, [loadData]);

    useEffect(() => {
        if (!liveStreaming) return;
        const socket = getSocket('/ws');
        const onAuditCreated = (entry: AuditLogItem) => {
            if (moduleFilter && entry.module !== moduleFilter) return;
            setLogs((prev) => [entry, ...prev.filter((i) => i.id !== entry.id)].slice(0, 100));
            setTotal((t) => t + 1);
            setStats((prev) =>
                prev
                    ? { ...prev, total: prev.total + 1, last24h: prev.last24h + 1 }
                    : prev
            );
        };
        socket.on('audit:created', onAuditCreated);
        return () => {
            socket.off('audit:created', onAuditCreated);
        };
    }, [liveStreaming, moduleFilter]);

    const formatTime = (iso: string) => {
        if (!iso) return '—';
        try {
            return new Date(iso).toLocaleString();
        } catch {
            return iso;
        }
    };

    const actionBadgeVariant = (action: string) => {
        if (action.includes('DELETE')) return 'error';
        if (action.includes('CREATE') || action.includes('REGISTER')) return 'success';
        if (action.includes('UPDATE') || action.includes('RESET')) return 'warning';
        return 'primary';
    };

    return (
        <RouteGuard
            requiredRoles={[
                UserRoleEnum.ADMIN,
                UserRoleEnum.SUPER_ADMIN,
                UserRoleEnum.SUPPORT_ADMIN,
            ]}
        >
            <div className="p-4 sm:p-6 lg:p-8 space-y-6">
                <PageHeader
                    title="Live Activity Audit Log"
                    description="Real-time stream of authentication, schema, permission, and configuration events"
                    icon={<Activity className="h-6 w-6 text-indigo-600 dark:text-indigo-400" />}
                    actions={
                        <div className="flex items-center gap-2">
                            <Button
                                variant="outline"
                                onClick={() => setLiveStreaming((s) => !s)}
                                leftIcon={
                                    liveStreaming ? (
                                        <PauseCircle className="h-4 w-4 text-emerald-500" />
                                    ) : (
                                        <PlayCircle className="h-4 w-4 text-slate-400" />
                                    )
                                }
                            >
                                {liveStreaming ? 'Live Stream On' : 'Stream Paused'}
                            </Button>
                            <Button
                                variant="primary"
                                onClick={loadData}
                                leftIcon={<RefreshCw className="h-4 w-4" />}
                            >
                                Refresh
                            </Button>
                        </div>
                    }
                />

                {/* Stats Row */}
                <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                    <Card className="p-5 flex items-center justify-between">
                        <div>
                            <p className="text-[11px] font-black uppercase tracking-wider text-slate-400">
                                Total Recorded Events
                            </p>
                            <p className="text-2xl font-black text-slate-900 dark:text-white mt-1">
                                {stats?.total ?? total}
                            </p>
                        </div>
                        <div className="p-3 rounded-2xl bg-indigo-500/10 text-indigo-600 dark:text-indigo-400">
                            <Shield className="h-6 w-6" />
                        </div>
                    </Card>
                    <Card className="p-5 flex items-center justify-between">
                        <div>
                            <p className="text-[11px] font-black uppercase tracking-wider text-slate-400">
                                Last 24 Hours
                            </p>
                            <p className="text-2xl font-black text-slate-900 dark:text-white mt-1">
                                {stats?.last24h ?? 0}
                            </p>
                        </div>
                        <div className="p-3 rounded-2xl bg-emerald-500/10 text-emerald-600 dark:text-emerald-400">
                            <Clock className="h-6 w-6" />
                        </div>
                    </Card>
                    <Card className="p-5 flex items-center justify-between">
                        <div>
                            <p className="text-[11px] font-black uppercase tracking-wider text-slate-400">
                                Active Modules
                            </p>
                            <p className="text-2xl font-black text-slate-900 dark:text-white mt-1">
                                {stats?.byModule.length ?? 0}
                            </p>
                        </div>
                        <div className="p-3 rounded-2xl bg-violet-500/10 text-violet-600 dark:text-violet-400">
                            <Layers className="h-6 w-6" />
                        </div>
                    </Card>
                </div>

                {/* Filters */}
                <Card className="p-4 flex flex-col sm:flex-row gap-3 items-stretch sm:items-center justify-between">
                    <div className="relative flex-1">
                        <Search className="h-4 w-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
                        <input
                            type="text"
                            value={searchQuery}
                            onChange={(e) => setSearchQuery(e.target.value)}
                            placeholder="Search by action, user email, module, or entity..."
                            className="w-full pl-10 pr-4 py-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
                        />
                    </div>
                    <select
                        value={moduleFilter}
                        onChange={(e) => setModuleFilter(e.target.value)}
                        className="px-3.5 py-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm font-semibold"
                    >
                        <option value="">All Modules</option>
                        {(stats?.byModule || []).map((m) => (
                            <option key={m.module} value={m.module}>
                                {m.module} ({m.count})
                            </option>
                        ))}
                    </select>
                    <div className="flex items-center gap-2 px-3 py-2 rounded-xl bg-slate-100 dark:bg-slate-800 text-xs font-bold">
                        <Radio
                            className={`h-3.5 w-3.5 ${
                                liveStreaming ? 'text-emerald-500 animate-pulse' : 'text-slate-400'
                            }`}
                        />
                        <span>{liveStreaming ? 'Connected (/ws)' : 'Paused'}</span>
                    </div>
                </Card>

                {/* Log Table */}
                <Card className="overflow-hidden">
                    <div className="overflow-x-auto">
                        <table className="w-full text-left border-collapse">
                            <thead>
                                <tr className="border-b border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-900/60 text-[10px] font-black uppercase tracking-wider text-slate-500">
                                    <th className="py-3 px-4">Timestamp</th>
                                    <th className="py-3 px-4">Action</th>
                                    <th className="py-3 px-4">Module</th>
                                    <th className="py-3 px-4">Actor</th>
                                    <th className="py-3 px-4">Entity</th>
                                    <th className="py-3 px-4 text-right">Details</th>
                                </tr>
                            </thead>
                            <tbody className="divide-y divide-slate-100 dark:divide-slate-800/70 text-xs">
                                {loading ? (
                                    <tr>
                                        <td colSpan={6} className="py-10 text-center text-slate-400">
                                            Loading audit events...
                                        </td>
                                    </tr>
                                ) : logs.length === 0 ? (
                                    <tr>
                                        <td colSpan={6} className="py-10 text-center text-slate-400">
                                            No audit events match your filter.
                                        </td>
                                    </tr>
                                ) : (
                                    logs.map((log) => (
                                        <tr
                                            key={log.id}
                                            className="hover:bg-slate-50 dark:hover:bg-slate-800/40 transition-colors"
                                        >
                                            <td className="py-3 px-4 whitespace-nowrap text-slate-500 font-mono text-[11px]">
                                                {formatTime(log.createdAt)}
                                            </td>
                                            <td className="py-3 px-4">
                                                <Badge variant={actionBadgeVariant(log.action)}>
                                                    {log.action}
                                                </Badge>
                                            </td>
                                            <td className="py-3 px-4 font-bold text-slate-700 dark:text-slate-300">
                                                {log.module}
                                            </td>
                                            <td className="py-3 px-4 text-slate-600 dark:text-slate-300">
                                                {log.userEmail || log.userName || 'System'}
                                            </td>
                                            <td className="py-3 px-4 font-mono text-[11px] text-slate-500">
                                                {log.entityType
                                                    ? `${log.entityType}${log.entityId ? ` #${log.entityId}` : ''}`
                                                    : '—'}
                                            </td>
                                            <td className="py-3 px-4 text-right">
                                                <button
                                                    onClick={() => setSelectedLog(log)}
                                                    className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-slate-100 dark:bg-slate-800 hover:bg-indigo-50 hover:text-indigo-600 text-[11px] font-bold transition-colors"
                                                >
                                                    <Eye className="h-3.5 w-3.5" />
                                                    Inspect
                                                </button>
                                            </td>
                                        </tr>
                                    ))
                                )}
                            </tbody>
                        </table>
                    </div>
                </Card>

                <Modal
                    isOpen={!!selectedLog}
                    onClose={() => setSelectedLog(null)}
                    title={selectedLog ? `Audit Event #${selectedLog.id}` : 'Audit Event'}
                    size="lg"
                >
                    {selectedLog && (
                        <div className="p-5 space-y-4 text-xs">
                            <div className="grid grid-cols-2 gap-3">
                                <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/60">
                                    <p className="text-[10px] font-black uppercase text-slate-400">Action</p>
                                    <p className="font-bold text-slate-900 dark:text-white mt-0.5">
                                        {selectedLog.action}
                                    </p>
                                </div>
                                <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/60">
                                    <p className="text-[10px] font-black uppercase text-slate-400">Actor</p>
                                    <p className="font-bold text-slate-900 dark:text-white mt-0.5">
                                        {selectedLog.userEmail || 'System'}
                                    </p>
                                </div>
                            </div>
                            <div className="p-3 rounded-xl bg-slate-900 text-slate-100 font-mono text-[11px] overflow-x-auto">
                                <pre>{JSON.stringify(selectedLog.details || {}, null, 2)}</pre>
                            </div>
                        </div>
                    )}
                </Modal>
            </div>
        </RouteGuard>
    );
}
