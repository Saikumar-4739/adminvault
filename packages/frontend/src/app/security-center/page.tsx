'use client';

import React, { useCallback, useEffect, useState } from 'react';
import {
    ShieldAlert,
    UserX,
    UserCheck,
    LogOut,
    KeyRound,
    Clock,
    CheckCircle2,
    ShieldCheck,
    RefreshCw,
} from 'lucide-react';
import { RouteGuard } from '@/components/auth/RouteGuard';
import { PageHeader } from '@/components/ui/PageHeader';
import { Card } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { Select } from '@/components/ui/Select';
import { Badge } from '@/components/ui/Badge';
import { IdRequestModel, UserRoleEnum } from '@bosvault/shared-models';
import { AlertMessages } from '@/lib/utils/AlertMessages';
import { useAuth } from '@/contexts/AuthContext';
import { authService } from '@/lib/api/services';
import { iamApi, tenantsApi, workflowsApi } from '@/lib/api/enterprise';

type TabId = 'iam' | 'mfa' | 'jit' | 'compliance';

export default function SecurityCenterPage() {
    const { user } = useAuth();
    const [activeTab, setActiveTab] = useState<TabId>('iam');

    const [users, setUsers] = useState<any[]>([]);
    const [sessions, setSessions] = useState<any[]>([]);
    const [mfaStatus, setMfaStatus] = useState<any>(null);
    const [mfaSetup, setMfaSetup] = useState<any>(null);
    const [mfaCode, setMfaCode] = useState('');
    const [jitRequests, setJitRequests] = useState<any[]>([]);
    const [jitForm, setJitForm] = useState({
        requestedRole: 'super_admin',
        reason: '',
        durationMinutes: '60',
    });
    const [compliance, setCompliance] = useState<any>(null);
    const [loading, setLoading] = useState(true);

    const loadAll = useCallback(async () => {
        if (!user?.companyId) return;
        setLoading(true);
        try {
            const [usersRes, sessionsRes, mfaRes, jitRes, compRes] = await Promise.allSettled([
                authService.getAllUsers(new IdRequestModel(user.companyId)),
                iamApi.listSessions(),
                iamApi.mfaStatus(),
                workflowsApi.listJit(),
                tenantsApi.complianceReport(user.companyId),
            ]);
            if (usersRes.status === 'fulfilled' && usersRes.value?.status) {
                setUsers(usersRes.value.users || []);
            }
            if (sessionsRes.status === 'fulfilled' && sessionsRes.value?.status) {
                setSessions(sessionsRes.value.data || []);
            }
            if (mfaRes.status === 'fulfilled' && mfaRes.value?.status) {
                setMfaStatus(mfaRes.value.data);
            }
            if (jitRes.status === 'fulfilled' && jitRes.value?.status) {
                setJitRequests(jitRes.value.data || []);
            }
            if (compRes.status === 'fulfilled' && compRes.value?.status) {
                setCompliance(compRes.value.data);
            }
        } finally {
            setLoading(false);
        }
    }, [user?.companyId]);

    useEffect(() => {
        loadAll();
    }, [loadAll]);

    const handleToggleUserStatus = async (u: any) => {
        const res = await iamApi.setUserStatus(u.id, !u.status);
        if (res?.status) {
            AlertMessages.getSuccessMessage(res.message);
            loadAll();
        } else {
            AlertMessages.getErrorMessage(res?.message || 'Failed');
        }
    };

    const handleForceLogout = async (u: any) => {
        const res = await iamApi.forceLogout(u.id);
        if (res?.status) {
            AlertMessages.getSuccessMessage(res.message);
            loadAll();
        } else {
            AlertMessages.getErrorMessage(res?.message || 'Failed');
        }
    };

    const handleRevokeSession = async (tokenId: number) => {
        const res = await iamApi.revokeSession(tokenId);
        if (res?.status) {
            AlertMessages.getSuccessMessage('Session revoked');
            loadAll();
        }
    };

    const handleSetupMfa = async () => {
        const res = await iamApi.setupMfa();
        if (res?.status) {
            setMfaSetup(res.data);
        }
    };

    const handleVerifyMfa = async (e: React.FormEvent) => {
        e.preventDefault();
        const res = await iamApi.verifyMfa(mfaCode);
        if (res?.status) {
            AlertMessages.getSuccessMessage('Two-factor authentication enabled');
            setMfaSetup(null);
            setMfaCode('');
            loadAll();
        } else {
            AlertMessages.getErrorMessage(res?.message || 'Invalid code');
        }
    };

    const handleDisableMfa = async () => {
        const res = await iamApi.disableMfa();
        if (res?.status) {
            AlertMessages.getSuccessMessage('MFA disabled');
            loadAll();
        }
    };

    const handleCreateJit = async (e: React.FormEvent) => {
        e.preventDefault();
        const res = await workflowsApi.createJit({
            requestedRole: jitForm.requestedRole,
            reason: jitForm.reason,
            durationMinutes: Number(jitForm.durationMinutes) || 60,
        });
        if (res?.status) {
            AlertMessages.getSuccessMessage('JIT access requested');
            setJitForm({ requestedRole: 'super_admin', reason: '', durationMinutes: '60' });
            loadAll();
        } else {
            AlertMessages.getErrorMessage(res?.message || 'Failed');
        }
    };

    return (
        <RouteGuard requiredRoles={[UserRoleEnum.ADMIN, UserRoleEnum.SUPER_ADMIN]}>
            <div className="p-4 sm:p-6 lg:p-8 space-y-6">
                <PageHeader
                    title="Security Center"
                    description="User suspension, active session control, TOTP MFA, JIT privileged access & compliance"
                    icon={<ShieldAlert className="h-6 w-6 text-indigo-600 dark:text-indigo-400" />}
                    actions={
                        <Button
                            variant="outline"
                            onClick={loadAll}
                            leftIcon={<RefreshCw className="h-4 w-4" />}
                        >
                            Refresh
                        </Button>
                    }
                />

                <div className="flex flex-wrap gap-2">
                    {[
                        { id: 'iam', label: 'Users & Sessions' },
                        { id: 'mfa', label: 'TOTP MFA (2FA)' },
                        { id: 'jit', label: 'JIT Privileged Access' },
                        { id: 'compliance', label: 'Compliance Reports' },
                    ].map((t) => (
                        <button
                            key={t.id}
                            onClick={() => setActiveTab(t.id as TabId)}
                            className={`px-4 py-2 rounded-xl text-xs font-black uppercase tracking-wider border transition-all ${
                                activeTab === t.id
                                    ? 'bg-indigo-600 text-white border-indigo-600'
                                    : 'bg-white dark:bg-slate-900 text-slate-600 dark:text-slate-300 border-slate-200 dark:border-slate-800'
                            }`}
                        >
                            {t.label}
                        </button>
                    ))}
                </div>

                {activeTab === 'iam' && (
                    <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
                        <Card className="lg:col-span-7 p-5 space-y-4">
                            <h3 className="text-sm font-black uppercase text-slate-900 dark:text-white">
                                User Lifecycle & Forced Logout
                            </h3>
                            <div className="space-y-2.5">
                                {users.map((u) => (
                                    <div
                                        key={u.id}
                                        className="flex flex-wrap items-center justify-between gap-3 p-3 rounded-xl border border-slate-200 dark:border-slate-800"
                                    >
                                        <div className="min-w-0">
                                            <div className="flex items-center gap-2">
                                                <span className="text-xs font-bold text-slate-900 dark:text-white">
                                                    {u.fullName}
                                                </span>
                                                <Badge variant={u.status ? 'success' : 'error'}>
                                                    {u.status ? 'Active' : 'Suspended'}
                                                </Badge>
                                                <Badge variant="neutral">{u.userRole}</Badge>
                                            </div>
                                            <p className="text-[11px] text-slate-500">{u.email}</p>
                                        </div>
                                        <div className="flex items-center gap-2">
                                            <Button
                                                size="sm"
                                                variant="outline"
                                                onClick={() => handleToggleUserStatus(u)}
                                                leftIcon={
                                                    u.status ? (
                                                        <UserX className="h-3.5 w-3.5 text-rose-500" />
                                                    ) : (
                                                        <UserCheck className="h-3.5 w-3.5 text-emerald-500" />
                                                    )
                                                }
                                            >
                                                {u.status ? 'Suspend' : 'Activate'}
                                            </Button>
                                            <Button
                                                size="sm"
                                                variant="outline"
                                                onClick={() => handleForceLogout(u)}
                                                leftIcon={<LogOut className="h-3.5 w-3.5" />}
                                            >
                                                Force Logout
                                            </Button>
                                        </div>
                                    </div>
                                ))}
                            </div>
                        </Card>

                        <Card className="lg:col-span-5 p-5 space-y-4">
                            <h3 className="text-sm font-black uppercase text-slate-900 dark:text-white">
                                Active Refresh Sessions ({sessions.length})
                            </h3>
                            {loading ? (
                                <p className="text-xs text-slate-400">Loading sessions...</p>
                            ) : sessions.length === 0 ? (
                                <p className="text-xs text-slate-400">No active sessions.</p>
                            ) : (
                                <div className="space-y-2 max-h-96 overflow-y-auto">
                                    {sessions.map((s) => (
                                        <div
                                            key={s.id}
                                            className="flex items-center justify-between gap-2 p-3 rounded-xl bg-slate-50 dark:bg-slate-800/50 text-xs"
                                        >
                                            <div className="min-w-0">
                                                <p className="font-bold truncate">{s.userEmail}</p>
                                                <p className="text-[10px] text-slate-400">
                                                    Expires: {s.expiresAt ? new Date(s.expiresAt).toLocaleDateString() : '—'}
                                                </p>
                                            </div>
                                            <Button
                                                size="sm"
                                                variant="outline"
                                                onClick={() => handleRevokeSession(s.id)}
                                            >
                                                Revoke
                                            </Button>
                                        </div>
                                    ))}
                                </div>
                            )}
                        </Card>
                    </div>
                )}

                {activeTab === 'mfa' && (
                    <Card className="p-6 max-w-2xl space-y-4">
                        <div className="flex items-center justify-between">
                            <div className="flex items-center gap-3">
                                <KeyRound className="h-6 w-6 text-indigo-500" />
                                <div>
                                    <h3 className="text-sm font-black uppercase text-slate-900 dark:text-white">
                                        Authenticator App (TOTP MFA)
                                    </h3>
                                    <p className="text-xs text-slate-500">
                                        RFC 6238 6-digit verification with backup recovery codes
                                    </p>
                                </div>
                            </div>
                            <Badge variant={mfaStatus?.isEnabled ? 'success' : 'warning'}>
                                {mfaStatus?.isEnabled ? 'Enabled' : 'Disabled'}
                            </Badge>
                        </div>

                        {mfaStatus?.isEnabled ? (
                            <div className="space-y-3 pt-2">
                                <p className="text-xs text-slate-600 dark:text-slate-300">
                                    Your account is protected with TOTP 2FA ({mfaStatus.backupCodesCount} backup codes stored).
                                </p>
                                <Button variant="danger" onClick={handleDisableMfa}>
                                    Disable MFA
                                </Button>
                            </div>
                        ) : !mfaSetup ? (
                            <Button variant="primary" onClick={handleSetupMfa}>
                                Generate Authenticator Secret
                            </Button>
                        ) : (
                            <form onSubmit={handleVerifyMfa} className="space-y-4 pt-2">
                                <div className="p-4 rounded-xl bg-slate-50 dark:bg-slate-800/60 space-y-2 text-xs">
                                    <p className="font-bold">1. Add this secret key to Google Authenticator / 1Password:</p>
                                    <p className="font-mono text-sm font-black text-indigo-600 dark:text-indigo-400 select-all">
                                        {mfaSetup.secret}
                                    </p>
                                    <p className="text-[11px] text-slate-500 break-all">
                                        URI: {mfaSetup.otpauthUri}
                                    </p>
                                </div>
                                <Input
                                    label="2. Enter 6-Digit Authenticator Code"
                                    value={mfaCode}
                                    onChange={(e) => setMfaCode(e.target.value)}
                                    placeholder="123456"
                                    required
                                />
                                <Button type="submit" variant="primary">
                                    Verify & Enable MFA
                                </Button>
                            </form>
                        )}
                    </Card>
                )}

                {activeTab === 'jit' && (
                    <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
                        <Card className="lg:col-span-5 p-5 space-y-4">
                            <h3 className="text-sm font-black uppercase text-slate-900 dark:text-white">
                                Request Just-In-Time (JIT) Access
                            </h3>
                            <form onSubmit={handleCreateJit} className="space-y-3">
                                <Select
                                    label="Requested Role"
                                    value={jitForm.requestedRole}
                                    onChange={(e) =>
                                        setJitForm({ ...jitForm, requestedRole: e.target.value })
                                    }
                                    options={[
                                        { value: 'super_admin', label: 'Super Admin' },
                                        { value: 'admin', label: 'Company Admin' },
                                        { value: 'support_admin', label: 'Support Admin' },
                                    ]}
                                />
                                <Input
                                    label="Duration (Minutes)"
                                    type="number"
                                    value={jitForm.durationMinutes}
                                    onChange={(e) =>
                                        setJitForm({ ...jitForm, durationMinutes: e.target.value })
                                    }
                                />
                                <Input
                                    label="Business Justification"
                                    value={jitForm.reason}
                                    onChange={(e) => setJitForm({ ...jitForm, reason: e.target.value })}
                                    placeholder="e.g. Emergency firewall rule update"
                                    required
                                />
                                <Button type="submit" variant="primary" className="w-full">
                                    Submit JIT Request
                                </Button>
                            </form>
                        </Card>

                        <Card className="lg:col-span-7 p-5 space-y-4">
                            <h3 className="text-sm font-black uppercase text-slate-900 dark:text-white">
                                Temporary Elevation Queue ({jitRequests.length})
                            </h3>
                            <div className="space-y-2.5">
                                {jitRequests.map((j) => (
                                    <div
                                        key={j.id}
                                        className="flex flex-wrap items-center justify-between gap-3 p-3 rounded-xl border border-slate-200 dark:border-slate-800 text-xs"
                                    >
                                        <div>
                                            <div className="flex items-center gap-2">
                                                <span className="font-bold">{j.userEmail}</span>
                                                <Badge variant="primary">{j.requestedRole}</Badge>
                                                <Badge
                                                    variant={
                                                        j.status === 'approved'
                                                            ? 'success'
                                                            : j.status === 'pending'
                                                            ? 'warning'
                                                            : 'neutral'
                                                    }
                                                >
                                                    {j.status}
                                                </Badge>
                                            </div>
                                            <p className="text-slate-500 mt-0.5">
                                                {j.reason} • {j.durationMinutes}m
                                            </p>
                                        </div>
                                        <div className="flex gap-2">
                                            {j.status === 'pending' && (
                                                <Button
                                                    size="sm"
                                                    variant="primary"
                                                    onClick={async () => {
                                                        await workflowsApi.approveJit(j.id);
                                                        loadAll();
                                                    }}
                                                >
                                                    Approve
                                                </Button>
                                            )}
                                            {j.status === 'approved' && (
                                                <Button
                                                    size="sm"
                                                    variant="outline"
                                                    onClick={async () => {
                                                        await workflowsApi.revokeJit(j.id);
                                                        loadAll();
                                                    }}
                                                >
                                                    Revoke
                                                </Button>
                                            )}
                                        </div>
                                    </div>
                                ))}
                            </div>
                        </Card>
                    </div>
                )}

                {activeTab === 'compliance' && compliance && (
                    <div className="space-y-4">
                        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
                            <Card className="p-4">
                                <p className="text-[10px] font-black uppercase text-slate-400">MFA Adoption</p>
                                <p className="text-2xl font-black text-indigo-600 mt-1">
                                    {compliance.mfaAdoptionRate}%
                                </p>
                            </Card>
                            <Card className="p-4">
                                <p className="text-[10px] font-black uppercase text-slate-400">Disk Encryption</p>
                                <p className="text-2xl font-black text-emerald-600 mt-1">
                                    {compliance.encryptionRate}%
                                </p>
                            </Card>
                            <Card className="p-4">
                                <p className="text-[10px] font-black uppercase text-slate-400">Audit Events</p>
                                <p className="text-2xl font-black text-slate-900 dark:text-white mt-1">
                                    {compliance.auditLogEvents}
                                </p>
                            </Card>
                            <Card className="p-4">
                                <p className="text-[10px] font-black uppercase text-slate-400">Data Retention</p>
                                <p className="text-2xl font-black text-slate-900 dark:text-white mt-1">
                                    {compliance.retentionDays}d
                                </p>
                            </Card>
                        </div>

                        <Card className="p-5 space-y-3">
                            <h3 className="text-sm font-black uppercase text-slate-900 dark:text-white">
                                SOC 2 / ISO 27001 / GDPR / HIPAA Control Checks
                            </h3>
                            {(compliance.controls || []).map((c: any, idx: number) => (
                                <div
                                    key={idx}
                                    className="flex items-center justify-between p-3.5 rounded-xl border border-slate-200 dark:border-slate-800 text-xs"
                                >
                                    <div className="flex items-center gap-3">
                                        {c.status === 'passing' ? (
                                            <CheckCircle2 className="h-4 w-4 text-emerald-500" />
                                        ) : (
                                            <Clock className="h-4 w-4 text-amber-500" />
                                        )}
                                        <div>
                                            <p className="font-bold text-slate-900 dark:text-white">
                                                {c.framework} — {c.control}
                                            </p>
                                            <p className="text-slate-500">{c.metric}</p>
                                        </div>
                                    </div>
                                    <Badge variant={c.status === 'passing' ? 'success' : 'warning'}>
                                        {c.status}
                                    </Badge>
                                </div>
                            ))}
                        </Card>
                    </div>
                )}
            </div>
        </RouteGuard>
    );
}
