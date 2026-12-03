'use client';

import React, { useCallback, useEffect, useState } from 'react';
import { Globe, Key, Webhook, Save, Plus, Trash2, Send, Building2 } from 'lucide-react';
import { RouteGuard } from '@/components/auth/RouteGuard';
import { PageHeader } from '@/components/ui/PageHeader';
import { Card } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { Select } from '@/components/ui/Select';
import { Badge } from '@/components/ui/Badge';
import { UserRoleEnum } from '@bosvault/shared-models';
import { AlertMessages } from '@/lib/utils/AlertMessages';
import { useAuth } from '@/contexts/AuthContext';
import { integrationsApi, tenantsApi } from '@/lib/api/enterprise';

export default function TenantAdminPage() {
    const { user } = useAuth();
    const [activeTab, setActiveTab] = useState<'settings' | 'tenants' | 'apis'>('settings');
    const [settings, setSettings] = useState<any>(null);
    const [overview, setOverview] = useState<any[]>([]);
    const [apiKeys, setApiKeys] = useState<any[]>([]);
    const [webhooks, setWebhooks] = useState<any[]>([]);
    const [newPlainKey, setNewPlainKey] = useState<string | null>(null);
    const [keyName, setKeyName] = useState('');
    const [hookForm, setHookForm] = useState({ name: '', url: '' });
    const [saving, setSaving] = useState(false);

    const loadAll = useCallback(async () => {
        const [stRes, ovRes, akRes, whRes] = await Promise.allSettled([
            tenantsApi.getSettings(user?.companyId),
            tenantsApi.overview(),
            integrationsApi.listApiKeys(),
            integrationsApi.listWebhooks(),
        ]);
        if (stRes.status === 'fulfilled' && stRes.value?.status) setSettings(stRes.value.data);
        if (ovRes.status === 'fulfilled' && ovRes.value?.status) setOverview(ovRes.value.data || []);
        if (akRes.status === 'fulfilled' && akRes.value?.status) setApiKeys(akRes.value.data || []);
        if (whRes.status === 'fulfilled' && whRes.value?.status) setWebhooks(whRes.value.data || []);
    }, [user?.companyId]);

    useEffect(() => {
        loadAll();
    }, [loadAll]);

    const saveSettings = async (e: React.FormEvent) => {
        e.preventDefault();
        if (!settings) return;
        setSaving(true);
        try {
            const res = await tenantsApi.updateSettings({
                companyId: settings.companyId,
                status: settings.status,
                domain: settings.domain,
                timezone: settings.timezone,
                language: settings.language,
                currency: settings.currency,
                primaryColor: settings.primaryColor,
                passwordMinLength: Number(settings.passwordMinLength),
                requireMfa: Boolean(settings.requireMfa),
                retentionDays: Number(settings.retentionDays),
                featureFlags: settings.featureFlags,
            });
            if (res?.status) AlertMessages.getSuccessMessage('Tenant settings saved');
        } finally {
            setSaving(false);
        }
    };

    const handleCreateKey = async (e: React.FormEvent) => {
        e.preventDefault();
        const res = await integrationsApi.createApiKey({
            name: keyName,
            scopes: ['read:assets', 'read:users', 'read:audit'],
        });
        if (res?.status) {
            setNewPlainKey(res.data.plainKey);
            setKeyName('');
            loadAll();
        }
    };

    const handleCreateWebhook = async (e: React.FormEvent) => {
        e.preventDefault();
        const res = await integrationsApi.createWebhook({
            name: hookForm.name,
            url: hookForm.url,
            events: ['audit:created', 'asset:created'],
        });
        if (res?.status) {
            AlertMessages.getSuccessMessage('Webhook created');
            setHookForm({ name: '', url: '' });
            loadAll();
        }
    };

    return (
        <RouteGuard requiredRoles={[UserRoleEnum.ADMIN, UserRoleEnum.SUPER_ADMIN]}>
            <div className="p-4 sm:p-6 lg:p-8 space-y-6">
                <PageHeader
                    title="Tenant Policies & API Integrations"
                    description="Multi-tenant branding, security policies, cross-tenant MSP view, API keys & webhooks"
                    icon={<Globe className="h-6 w-6 text-indigo-600 dark:text-indigo-400" />}
                />

                <div className="flex flex-wrap gap-2">
                    {[
                        { id: 'settings', label: 'Tenant Settings & Policies' },
                        { id: 'tenants', label: 'Cross-Tenant Overview' },
                        { id: 'apis', label: 'Public API Keys & Webhooks' },
                    ].map((t) => (
                        <button
                            key={t.id}
                            onClick={() => setActiveTab(t.id as any)}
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

                {activeTab === 'settings' && settings && (
                    <Card className="p-6 max-w-3xl">
                        <form onSubmit={saveSettings} className="space-y-4">
                            <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
                                <Select
                                    label="Workspace Status"
                                    value={settings.status}
                                    onChange={(e) => setSettings({ ...settings, status: e.target.value })}
                                    options={[
                                        { value: 'active', label: 'Active' },
                                        { value: 'suspended', label: 'Suspended' },
                                    ]}
                                />
                                <Input
                                    label="Custom Domain"
                                    value={settings.domain || ''}
                                    onChange={(e) => setSettings({ ...settings, domain: e.target.value })}
                                    placeholder="vault.company.com"
                                />
                                <Input
                                    label="Brand Color"
                                    value={settings.primaryColor || '#4f46e5'}
                                    onChange={(e) =>
                                        setSettings({ ...settings, primaryColor: e.target.value })
                                    }
                                />
                            </div>
                            <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
                                <Input
                                    label="Time Zone"
                                    value={settings.timezone}
                                    onChange={(e) => setSettings({ ...settings, timezone: e.target.value })}
                                />
                                <Input
                                    label="Language"
                                    value={settings.language}
                                    onChange={(e) => setSettings({ ...settings, language: e.target.value })}
                                />
                                <Input
                                    label="Currency"
                                    value={settings.currency}
                                    onChange={(e) => setSettings({ ...settings, currency: e.target.value })}
                                />
                            </div>
                            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                                <Input
                                    label="Min Password Length"
                                    type="number"
                                    value={String(settings.passwordMinLength)}
                                    onChange={(e) =>
                                        setSettings({ ...settings, passwordMinLength: e.target.value })
                                    }
                                />
                                <Input
                                    label="Audit & Data Retention (Days)"
                                    type="number"
                                    value={String(settings.retentionDays)}
                                    onChange={(e) =>
                                        setSettings({ ...settings, retentionDays: e.target.value })
                                    }
                                />
                            </div>
                            <label className="flex items-center gap-2 text-xs font-bold cursor-pointer">
                                <input
                                    type="checkbox"
                                    checked={Boolean(settings.requireMfa)}
                                    onChange={(e) =>
                                        setSettings({ ...settings, requireMfa: e.target.checked })
                                    }
                                    className="h-4 w-4 rounded border-slate-300 text-indigo-600"
                                />
                                Enforce MFA for all users in this tenant
                            </label>
                            <Button
                                type="submit"
                                variant="primary"
                                isLoading={saving}
                                leftIcon={<Save className="h-4 w-4" />}
                            >
                                Save Tenant Policies
                            </Button>
                        </form>
                    </Card>
                )}

                {activeTab === 'tenants' && (
                    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                        {overview.map((t) => (
                            <Card key={t.companyId} className="p-5 space-y-3">
                                <div className="flex items-start justify-between">
                                    <div className="flex items-center gap-2">
                                        <Building2 className="h-5 w-5 text-indigo-500" />
                                        <div>
                                            <h3 className="text-sm font-black">{t.companyName}</h3>
                                            <p className="text-[11px] text-slate-500">{t.location}</p>
                                        </div>
                                    </div>
                                    <Badge variant={t.status === 'active' ? 'success' : 'error'}>
                                        {t.status}
                                    </Badge>
                                </div>
                                <div className="grid grid-cols-3 gap-2 pt-2 border-t border-slate-100 dark:border-slate-800 text-center text-xs">
                                    <div>
                                        <p className="text-[10px] text-slate-400 font-bold">Users</p>
                                        <p className="font-black">{t.usersCount}</p>
                                    </div>
                                    <div>
                                        <p className="text-[10px] text-slate-400 font-bold">Assets</p>
                                        <p className="font-black">{t.assetsCount}</p>
                                    </div>
                                    <div>
                                        <p className="text-[10px] text-slate-400 font-bold">Health</p>
                                        <p className="font-black text-emerald-600">{t.healthScore}%</p>
                                    </div>
                                </div>
                            </Card>
                        ))}
                    </div>
                )}

                {activeTab === 'apis' && (
                    <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                        <Card className="p-5 space-y-4">
                            <div className="flex items-center gap-2">
                                <Key className="h-4 w-4 text-indigo-500" />
                                <h3 className="text-sm font-black uppercase">Public API Keys</h3>
                            </div>
                            <form onSubmit={handleCreateKey} className="flex gap-2">
                                <Input
                                    label="API Key Name"
                                    value={keyName}
                                    onChange={(e) => setKeyName(e.target.value)}
                                    placeholder="e.g. HRIS Sync"
                                    required
                                />
                                <Button type="submit" variant="primary" leftIcon={<Plus className="h-4 w-4" />}>
                                    Generate
                                </Button>
                            </form>
                            {newPlainKey && (
                                <div className="p-3 rounded-xl bg-amber-50 dark:bg-amber-950/30 border border-amber-200 text-xs">
                                    <p className="font-bold text-amber-800 dark:text-amber-300">Copy API Key now:</p>
                                    <p className="font-mono break-all select-all mt-1">{newPlainKey}</p>
                                </div>
                            )}
                            <div className="space-y-2">
                                {apiKeys.map((k) => (
                                    <div
                                        key={k.id}
                                        className="flex items-center justify-between p-3 rounded-xl border border-slate-200 dark:border-slate-800 text-xs"
                                    >
                                        <div>
                                            <p className="font-bold">{k.name}</p>
                                            <p className="font-mono text-slate-500">{k.keyPrefix}...</p>
                                        </div>
                                        <button
                                            onClick={async () => {
                                                await integrationsApi.deleteApiKey(k.id);
                                                loadAll();
                                            }}
                                            className="p-1.5 text-slate-400 hover:text-rose-500"
                                        >
                                            <Trash2 className="h-4 w-4" />
                                        </button>
                                    </div>
                                ))}
                            </div>
                        </Card>

                        <Card className="p-5 space-y-4">
                            <div className="flex items-center gap-2">
                                <Webhook className="h-4 w-4 text-indigo-500" />
                                <h3 className="text-sm font-black uppercase">Outbound Webhooks</h3>
                            </div>
                            <form onSubmit={handleCreateWebhook} className="space-y-2">
                                <Input
                                    label="Webhook Name"
                                    value={hookForm.name}
                                    onChange={(e) => setHookForm({ ...hookForm, name: e.target.value })}
                                    required
                                />
                                <Input
                                    label="Target URL"
                                    value={hookForm.url}
                                    onChange={(e) => setHookForm({ ...hookForm, url: e.target.value })}
                                    placeholder="https://hooks.example.com/adminvault"
                                    required
                                />
                                <Button type="submit" variant="primary" leftIcon={<Plus className="h-4 w-4" />}>
                                    Register Webhook
                                </Button>
                            </form>
                            <div className="space-y-2">
                                {webhooks.map((w) => (
                                    <div
                                        key={w.id}
                                        className="flex items-center justify-between gap-2 p-3 rounded-xl border border-slate-200 dark:border-slate-800 text-xs"
                                    >
                                        <div className="min-w-0">
                                            <p className="font-bold truncate">{w.name}</p>
                                            <p className="text-slate-500 truncate">{w.url}</p>
                                            {w.lastStatus && (
                                                <Badge variant="neutral" className="mt-1">
                                                    {w.lastStatus}
                                                </Badge>
                                            )}
                                        </div>
                                        <div className="flex gap-1 shrink-0">
                                            <Button
                                                size="sm"
                                                variant="outline"
                                                onClick={async () => {
                                                    const r = await integrationsApi.testWebhook(w.id);
                                                    AlertMessages.getSuccessMessage(r.message);
                                                    loadAll();
                                                }}
                                                leftIcon={<Send className="h-3 w-3" />}
                                            >
                                                Test
                                            </Button>
                                            <button
                                                onClick={async () => {
                                                    await integrationsApi.deleteWebhook(w.id);
                                                    loadAll();
                                                }}
                                                className="p-1.5 text-slate-400 hover:text-rose-500"
                                            >
                                                <Trash2 className="h-4 w-4" />
                                            </button>
                                        </div>
                                    </div>
                                ))}
                            </div>
                        </Card>
                    </div>
                )}
            </div>
        </RouteGuard>
    );
}
