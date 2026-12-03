'use client';

import React, { useCallback, useEffect, useState } from 'react';
import { Sparkles, Play, Plus, Trash2, CheckSquare, Square, Search, Wand2 } from 'lucide-react';
import { RouteGuard } from '@/components/auth/RouteGuard';
import { PageHeader } from '@/components/ui/PageHeader';
import { Card } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { Select } from '@/components/ui/Select';
import { Badge } from '@/components/ui/Badge';
import { UserRoleEnum } from '@bosvault/shared-models';
import { AlertMessages } from '@/lib/utils/AlertMessages';
import { intelligenceApi, workflowsApi } from '@/lib/api/enterprise';

export default function AutomationPage() {
    const [activeTab, setActiveTab] = useState<'recipes' | 'checklists' | 'ai'>('recipes');
    const [recipes, setRecipes] = useState<any[]>([]);
    const [checklists, setChecklists] = useState<any[]>([]);
    const [recipeForm, setRecipeForm] = useState({
        name: '',
        triggerEvent: 'asset.created',
        actionType: 'send_notification',
    });
    const [chkForm, setChkForm] = useState({
        employeeName: '',
        employeeEmail: '',
        checklistType: 'onboarding' as 'onboarding' | 'offboarding',
    });
    const [nlQuery, setNlQuery] = useState('');
    const [nlResults, setNlResults] = useState<any>(null);
    const [triageForm, setTriageForm] = useState({ subject: '', description: '' });
    const [triageResult, setTriageResult] = useState<any>(null);

    const loadAll = useCallback(async () => {
        const [rRes, cRes] = await Promise.allSettled([
            workflowsApi.listRecipes(),
            workflowsApi.listChecklists(),
        ]);
        if (rRes.status === 'fulfilled' && rRes.value?.status) setRecipes(rRes.value.data || []);
        if (cRes.status === 'fulfilled' && cRes.value?.status) setChecklists(cRes.value.data || []);
    }, []);

    useEffect(() => {
        loadAll();
    }, [loadAll]);

    const handleAddRecipe = async (e: React.FormEvent) => {
        e.preventDefault();
        const res = await workflowsApi.createRecipe(recipeForm);
        if (res?.status) {
            AlertMessages.getSuccessMessage('Automation recipe created');
            setRecipeForm({ name: '', triggerEvent: 'asset.created', actionType: 'send_notification' });
            loadAll();
        }
    };

    const handleAddChecklist = async (e: React.FormEvent) => {
        e.preventDefault();
        const res = await workflowsApi.createChecklist(chkForm);
        if (res?.status) {
            AlertMessages.getSuccessMessage('Lifecycle checklist created');
            setChkForm({ employeeName: '', employeeEmail: '', checklistType: 'onboarding' });
            loadAll();
        }
    };

    const toggleTask = async (checklist: any, taskId: string) => {
        const updatedTasks = checklist.tasks.map((t: any) =>
            t.id === taskId ? { ...t, completed: !t.completed } : t
        );
        const res = await workflowsApi.updateChecklist(checklist.id, updatedTasks);
        if (res?.status) loadAll();
    };

    const runNlSearch = async (e: React.FormEvent) => {
        e.preventDefault();
        const res = await intelligenceApi.nlSearch(nlQuery);
        if (res?.status) setNlResults(res.data);
    };

    const runTriage = async (e: React.FormEvent) => {
        e.preventDefault();
        const res = await intelligenceApi.triageTicket(triageForm.subject, triageForm.description);
        if (res?.status) setTriageResult(res.data);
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
                    title="Automation & AI Operations"
                    description="If-X-Then-Y automation recipes, onboarding/offboarding checklists, NL search & AI ticket triage"
                    icon={<Sparkles className="h-6 w-6 text-indigo-600 dark:text-indigo-400" />}
                />

                <div className="flex flex-wrap gap-2">
                    {[
                        { id: 'recipes', label: 'Automation Recipes' },
                        { id: 'checklists', label: 'Onboarding / Offboarding' },
                        { id: 'ai', label: 'AI Search & Ticket Triage' },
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

                {activeTab === 'recipes' && (
                    <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
                        <Card className="lg:col-span-5 p-5 space-y-4">
                            <h3 className="text-sm font-black uppercase">New Automation Recipe</h3>
                            <form onSubmit={handleAddRecipe} className="space-y-3">
                                <Input
                                    label="Recipe Name"
                                    value={recipeForm.name}
                                    onChange={(e) => setRecipeForm({ ...recipeForm, name: e.target.value })}
                                    placeholder="e.g. Notify IT on unencrypted device"
                                    required
                                />
                                <Select
                                    label="When Trigger (If X)"
                                    value={recipeForm.triggerEvent}
                                    onChange={(e) =>
                                        setRecipeForm({ ...recipeForm, triggerEvent: e.target.value })
                                    }
                                    options={[
                                        { value: 'asset.created', label: 'Asset Created' },
                                        { value: 'user.registered', label: 'User Registered' },
                                        { value: 'ticket.urgent', label: 'Urgent Ticket Created' },
                                        { value: 'license.expiring', label: 'License Expiring Soon' },
                                    ]}
                                />
                                <Select
                                    label="Perform Action (Then Y)"
                                    value={recipeForm.actionType}
                                    onChange={(e) =>
                                        setRecipeForm({ ...recipeForm, actionType: e.target.value })
                                    }
                                    options={[
                                        { value: 'send_notification', label: 'Send In-App Notification' },
                                        { value: 'send_email', label: 'Send Email Alert' },
                                        { value: 'trigger_webhook', label: 'Trigger Outbound Webhook' },
                                        { value: 'create_checklist', label: 'Create Onboarding Checklist' },
                                    ]}
                                />
                                <Button type="submit" variant="primary" leftIcon={<Plus className="h-4 w-4" />} className="w-full">
                                    Save Recipe
                                </Button>
                            </form>
                        </Card>

                        <Card className="lg:col-span-7 p-5 space-y-3">
                            <h3 className="text-sm font-black uppercase">Active Recipes ({recipes.length})</h3>
                            {recipes.length === 0 ? (
                                <p className="text-xs text-slate-400">No automation recipes yet.</p>
                            ) : (
                                recipes.map((r) => (
                                    <div
                                        key={r.id}
                                        className="flex flex-wrap items-center justify-between gap-2 p-3.5 rounded-xl border border-slate-200 dark:border-slate-800 text-xs"
                                    >
                                        <div>
                                            <p className="font-bold">{r.name}</p>
                                            <p className="text-slate-500">
                                                If <span className="font-mono">{r.triggerEvent}</span> →{' '}
                                                <span className="font-mono">{r.actionType}</span> • Runs: {r.runCount}
                                            </p>
                                        </div>
                                        <div className="flex gap-2">
                                            <Button
                                                size="sm"
                                                variant="outline"
                                                onClick={async () => {
                                                    const res = await workflowsApi.triggerRecipe(r.id);
                                                    AlertMessages.getSuccessMessage(res.message);
                                                    loadAll();
                                                }}
                                                leftIcon={<Play className="h-3 w-3" />}
                                            >
                                                Run Now
                                            </Button>
                                            <button
                                                onClick={async () => {
                                                    await workflowsApi.deleteRecipe(r.id);
                                                    loadAll();
                                                }}
                                                className="p-1.5 text-slate-400 hover:text-rose-500"
                                            >
                                                <Trash2 className="h-4 w-4" />
                                            </button>
                                        </div>
                                    </div>
                                ))
                            )}
                        </Card>
                    </div>
                )}

                {activeTab === 'checklists' && (
                    <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
                        <Card className="lg:col-span-4 p-5 space-y-4">
                            <h3 className="text-sm font-black uppercase">Launch Lifecycle Checklist</h3>
                            <form onSubmit={handleAddChecklist} className="space-y-3">
                                <Input
                                    label="Employee Name"
                                    value={chkForm.employeeName}
                                    onChange={(e) => setChkForm({ ...chkForm, employeeName: e.target.value })}
                                    required
                                />
                                <Input
                                    label="Employee Email"
                                    type="email"
                                    value={chkForm.employeeEmail}
                                    onChange={(e) => setChkForm({ ...chkForm, employeeEmail: e.target.value })}
                                    required
                                />
                                <Select
                                    label="Lifecycle Type"
                                    value={chkForm.checklistType}
                                    onChange={(e) =>
                                        setChkForm({
                                            ...chkForm,
                                            checklistType: e.target.value as 'onboarding' | 'offboarding',
                                        })
                                    }
                                    options={[
                                        { value: 'onboarding', label: 'Onboarding' },
                                        { value: 'offboarding', label: 'Offboarding' },
                                    ]}
                                />
                                <Button type="submit" variant="primary" className="w-full">
                                    Create Checklist
                                </Button>
                            </form>
                        </Card>

                        <div className="lg:col-span-8 space-y-4">
                            {checklists.map((c) => (
                                <Card key={c.id} className="p-5 space-y-3">
                                    <div className="flex items-center justify-between">
                                        <div>
                                            <h4 className="text-sm font-black">
                                                {c.employeeName} ({c.employeeEmail})
                                            </h4>
                                            <p className="text-[11px] uppercase font-bold text-slate-400">
                                                {c.checklistType}
                                            </p>
                                        </div>
                                        <Badge variant={c.status === 'completed' ? 'success' : 'warning'}>
                                            {c.status.replace('_', ' ')}
                                        </Badge>
                                    </div>
                                    <div className="space-y-1.5">
                                        {(c.tasks || []).map((t: any) => (
                                            <button
                                                key={t.id}
                                                type="button"
                                                onClick={() => toggleTask(c, t.id)}
                                                className="w-full flex items-center justify-between p-2.5 rounded-xl bg-slate-50 dark:bg-slate-800/50 text-xs text-left hover:bg-indigo-50/50"
                                            >
                                                <div className="flex items-center gap-2.5">
                                                    {t.completed ? (
                                                        <CheckSquare className="h-4 w-4 text-emerald-500" />
                                                    ) : (
                                                        <Square className="h-4 w-4 text-slate-400" />
                                                    )}
                                                    <span className={t.completed ? 'line-through text-slate-400' : 'font-semibold'}>
                                                        {t.title}
                                                    </span>
                                                </div>
                                                <Badge variant="neutral">{t.category}</Badge>
                                            </button>
                                        ))}
                                    </div>
                                </Card>
                            ))}
                        </div>
                    </div>
                )}

                {activeTab === 'ai' && (
                    <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                        <Card className="p-5 space-y-4">
                            <div className="flex items-center gap-2">
                                <Search className="h-4 w-4 text-indigo-500" />
                                <h3 className="text-sm font-black uppercase">Natural-Language Search</h3>
                            </div>
                            <form onSubmit={runNlSearch} className="flex gap-2">
                                <Input
                                    label="Ask Admin Vault"
                                    value={nlQuery}
                                    onChange={(e) => setNlQuery(e.target.value)}
                                    placeholder="e.g. encrypted macbook or shadow it"
                                    required
                                />
                                <Button type="submit" variant="primary">
                                    Search
                                </Button>
                            </form>
                            {nlResults && (
                                <div className="space-y-3 text-xs">
                                    <p className="font-bold text-slate-500">
                                        Matches: {nlResults.assets?.length || 0} assets,{' '}
                                        {nlResults.users?.length || 0} users, {nlResults.saas?.length || 0} SaaS apps
                                    </p>
                                    {nlResults.assets?.map((a: any) => (
                                        <div key={a.id} className="p-2.5 rounded-xl bg-slate-50 dark:bg-slate-800/50">
                                            Asset: <strong>{a.model}</strong> ({a.serialNumber}) — {a.status}
                                        </div>
                                    ))}
                                    {nlResults.users?.map((u: any) => (
                                        <div key={u.id} className="p-2.5 rounded-xl bg-slate-50 dark:bg-slate-800/50">
                                            User: <strong>{u.fullName}</strong> ({u.email}) — {u.role}
                                        </div>
                                    ))}
                                    {nlResults.saas?.map((s: any) => (
                                        <div key={s.id} className="p-2.5 rounded-xl bg-slate-50 dark:bg-slate-800/50">
                                            SaaS: <strong>{s.appName}</strong> (${s.monthlyCost}/mo)
                                        </div>
                                    ))}
                                </div>
                            )}
                        </Card>

                        <Card className="p-5 space-y-4">
                            <div className="flex items-center gap-2">
                                <Wand2 className="h-4 w-4 text-indigo-500" />
                                <h3 className="text-sm font-black uppercase">AI Ticket Auto-Triage</h3>
                            </div>
                            <form onSubmit={runTriage} className="space-y-3">
                                <Input
                                    label="Ticket Subject"
                                    value={triageForm.subject}
                                    onChange={(e) => setTriageForm({ ...triageForm, subject: e.target.value })}
                                    placeholder="e.g. Urgent VPN outage for remote team"
                                    required
                                />
                                <Input
                                    label="Description"
                                    value={triageForm.description}
                                    onChange={(e) =>
                                        setTriageForm({ ...triageForm, description: e.target.value })
                                    }
                                    placeholder="Users cannot reach internal network"
                                />
                                <Button type="submit" variant="primary">
                                    Analyze & Suggest Triage
                                </Button>
                            </form>
                            {triageResult && (
                                <div className="p-4 rounded-xl bg-indigo-50/50 dark:bg-indigo-950/30 border border-indigo-100 space-y-2 text-xs">
                                    <div className="flex gap-2">
                                        <Badge variant="primary">{triageResult.recommendedCategory}</Badge>
                                        <Badge variant="warning">{triageResult.recommendedPriority}</Badge>
                                        <Badge variant="neutral">SLA: {triageResult.slaHours}h</Badge>
                                    </div>
                                    <ul className="list-disc pl-4 space-y-1 text-slate-600 dark:text-slate-300">
                                        {triageResult.suggestedActions?.map((s: string, i: number) => (
                                            <li key={i}>{s}</li>
                                        ))}
                                    </ul>
                                </div>
                            )}
                        </Card>
                    </div>
                )}
            </div>
        </RouteGuard>
    );
}
