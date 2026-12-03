'use client';

import React, { useCallback, useEffect, useState } from 'react';
import { Leaf, DollarSign, AlertTriangle, Plus, Trash2, Recycle, Zap } from 'lucide-react';
import { RouteGuard } from '@/components/auth/RouteGuard';
import { PageHeader } from '@/components/ui/PageHeader';
import { Card } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { Select } from '@/components/ui/Select';
import { Badge } from '@/components/ui/Badge';
import { UserRoleEnum } from '@bosvault/shared-models';
import { AlertMessages } from '@/lib/utils/AlertMessages';
import { intelligenceApi } from '@/lib/api/enterprise';

export default function SaasEsgPage() {
    const [activeTab, setActiveTab] = useState<'saas' | 'esg'>('saas');
    const [saasData, setSaasData] = useState<any>({ summary: {}, items: [] });
    const [esgData, setEsgData] = useState<any>({ summary: {}, items: [] });

    const [saasForm, setSaasForm] = useState({
        appName: '',
        vendor: '',
        department: '',
        seatsPurchased: '10',
        seatsUsed: '7',
        monthlyCost: '199',
        renewalDate: '',
        isApproved: true,
    });

    const [esgForm, setEsgForm] = useState({
        assetModel: '',
        annualKwh: '48',
        eolStatus: 'active',
        notes: '',
    });

    const loadAll = useCallback(async () => {
        const [sRes, eRes] = await Promise.allSettled([
            intelligenceApi.listSaas(),
            intelligenceApi.listEsg(),
        ]);
        if (sRes.status === 'fulfilled' && sRes.value?.status) setSaasData(sRes.value.data);
        if (eRes.status === 'fulfilled' && eRes.value?.status) setEsgData(eRes.value.data);
    }, []);

    useEffect(() => {
        loadAll();
    }, [loadAll]);

    const addSaas = async (e: React.FormEvent) => {
        e.preventDefault();
        const res = await intelligenceApi.createSaas({
            appName: saasForm.appName,
            vendor: saasForm.vendor || null,
            department: saasForm.department || null,
            seatsPurchased: Number(saasForm.seatsPurchased) || 1,
            seatsUsed: Number(saasForm.seatsUsed) || 0,
            monthlyCost: Number(saasForm.monthlyCost) || 0,
            renewalDate: saasForm.renewalDate || null,
            isApproved: saasForm.isApproved,
        });
        if (res?.status) {
            AlertMessages.getSuccessMessage('SaaS subscription added');
            setSaasForm({
                appName: '',
                vendor: '',
                department: '',
                seatsPurchased: '10',
                seatsUsed: '7',
                monthlyCost: '199',
                renewalDate: '',
                isApproved: true,
            });
            loadAll();
        }
    };

    const addEsg = async (e: React.FormEvent) => {
        e.preventDefault();
        const res = await intelligenceApi.createEsg({
            assetModel: esgForm.assetModel,
            annualKwh: Number(esgForm.annualKwh) || 0,
            eolStatus: esgForm.eolStatus,
            notes: esgForm.notes || null,
        });
        if (res?.status) {
            AlertMessages.getSuccessMessage('ESG metric recorded');
            setEsgForm({ assetModel: '', annualKwh: '48', eolStatus: 'active', notes: '' });
            loadAll();
        }
    };

    return (
        <RouteGuard requiredRoles={[UserRoleEnum.ADMIN, UserRoleEnum.SUPER_ADMIN]}>
            <div className="p-4 sm:p-6 lg:p-8 space-y-6">
                <PageHeader
                    title="SaaS Spend, Shadow IT & ESG Carbon"
                    description="SaaS cost recovery, unapproved app discovery, device energy consumption & e-waste recycling"
                    icon={<Leaf className="h-6 w-6 text-emerald-600 dark:text-emerald-400" />}
                />

                <div className="flex gap-2">
                    <button
                        onClick={() => setActiveTab('saas')}
                        className={`px-4 py-2 rounded-xl text-xs font-black uppercase tracking-wider border ${
                            activeTab === 'saas'
                                ? 'bg-indigo-600 text-white border-indigo-600'
                                : 'bg-white dark:bg-slate-900 border-slate-200 dark:border-slate-800'
                        }`}
                    >
                        SaaS Spend & Shadow IT
                    </button>
                    <button
                        onClick={() => setActiveTab('esg')}
                        className={`px-4 py-2 rounded-xl text-xs font-black uppercase tracking-wider border ${
                            activeTab === 'esg'
                                ? 'bg-emerald-600 text-white border-emerald-600'
                                : 'bg-white dark:bg-slate-900 border-slate-200 dark:border-slate-800'
                        }`}
                    >
                        ESG & Carbon Tracking
                    </button>
                </div>

                {activeTab === 'saas' && (
                    <div className="space-y-6">
                        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
                            <Card className="p-4">
                                <p className="text-[10px] font-black uppercase text-slate-400">Monthly Spend</p>
                                <p className="text-2xl font-black mt-1">
                                    ${saasData.summary?.totalMonthlySpend ?? 0}
                                </p>
                            </Card>
                            <Card className="p-4">
                                <p className="text-[10px] font-black uppercase text-slate-400">Unused Seats</p>
                                <p className="text-2xl font-black text-amber-600 mt-1">
                                    {saasData.summary?.unusedSeats ?? 0}
                                </p>
                            </Card>
                            <Card className="p-4">
                                <p className="text-[10px] font-black uppercase text-slate-400">Recoverable / Mo</p>
                                <p className="text-2xl font-black text-emerald-600 mt-1">
                                    ${saasData.summary?.potentialMonthlySavings ?? 0}
                                </p>
                            </Card>
                            <Card className="p-4">
                                <p className="text-[10px] font-black uppercase text-slate-400">Shadow IT Apps</p>
                                <p className="text-2xl font-black text-rose-600 mt-1">
                                    {saasData.summary?.shadowItCount ?? 0}
                                </p>
                            </Card>
                        </div>

                        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
                            <Card className="lg:col-span-4 p-5">
                                <h3 className="text-sm font-black uppercase mb-3">Add SaaS Subscription</h3>
                                <form onSubmit={addSaas} className="space-y-3">
                                    <Input
                                        label="App Name"
                                        value={saasForm.appName}
                                        onChange={(e) => setSaasForm({ ...saasForm, appName: e.target.value })}
                                        required
                                    />
                                    <div className="grid grid-cols-2 gap-2">
                                        <Input
                                            label="Vendor"
                                            value={saasForm.vendor}
                                            onChange={(e) => setSaasForm({ ...saasForm, vendor: e.target.value })}
                                        />
                                        <Input
                                            label="Department"
                                            value={saasForm.department}
                                            onChange={(e) =>
                                                setSaasForm({ ...saasForm, department: e.target.value })
                                            }
                                        />
                                    </div>
                                    <div className="grid grid-cols-3 gap-2">
                                        <Input
                                            label="Seats"
                                            type="number"
                                            value={saasForm.seatsPurchased}
                                            onChange={(e) =>
                                                setSaasForm({ ...saasForm, seatsPurchased: e.target.value })
                                            }
                                        />
                                        <Input
                                            label="Used"
                                            type="number"
                                            value={saasForm.seatsUsed}
                                            onChange={(e) =>
                                                setSaasForm({ ...saasForm, seatsUsed: e.target.value })
                                            }
                                        />
                                        <Input
                                            label="$/Mo"
                                            type="number"
                                            value={saasForm.monthlyCost}
                                            onChange={(e) =>
                                                setSaasForm({ ...saasForm, monthlyCost: e.target.value })
                                            }
                                        />
                                    </div>
                                    <label className="flex items-center gap-2 text-xs font-bold cursor-pointer">
                                        <input
                                            type="checkbox"
                                            checked={saasForm.isApproved}
                                            onChange={(e) =>
                                                setSaasForm({ ...saasForm, isApproved: e.target.checked })
                                            }
                                        />
                                        IT-Approved App (uncheck for Shadow IT)
                                    </label>
                                    <Button type="submit" variant="primary" leftIcon={<Plus className="h-4 w-4" />} className="w-full">
                                        Save Subscription
                                    </Button>
                                </form>
                            </Card>

                            <Card className="lg:col-span-8 p-5 space-y-2.5">
                                <h3 className="text-sm font-black uppercase">SaaS Portfolio</h3>
                                {(saasData.items || []).map((s: any) => (
                                    <div
                                        key={s.id}
                                        className="flex flex-wrap items-center justify-between gap-2 p-3 rounded-xl border border-slate-200 dark:border-slate-800 text-xs"
                                    >
                                        <div>
                                            <div className="flex items-center gap-2">
                                                <span className="font-bold">{s.appName}</span>
                                                <Badge variant={s.isApproved ? 'success' : 'error'}>
                                                    {s.isApproved ? 'Approved' : 'Shadow IT'}
                                                </Badge>
                                            </div>
                                            <p className="text-slate-500">
                                                {s.seatsUsed}/{s.seatsPurchased} seats used • ${s.monthlyCost}/mo
                                            </p>
                                        </div>
                                        <button
                                            onClick={async () => {
                                                await intelligenceApi.deleteSaas(s.id);
                                                loadAll();
                                            }}
                                            className="p-1.5 text-slate-400 hover:text-rose-500"
                                        >
                                            <Trash2 className="h-4 w-4" />
                                        </button>
                                    </div>
                                ))}
                            </Card>
                        </div>
                    </div>
                )}

                {activeTab === 'esg' && (
                    <div className="space-y-6">
                        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
                            <Card className="p-4 flex items-center justify-between">
                                <div>
                                    <p className="text-[10px] font-black uppercase text-slate-400">Tracked Devices</p>
                                    <p className="text-2xl font-black mt-1">
                                        {esgData.summary?.trackedDevices ?? 0}
                                    </p>
                                </div>
                                <Leaf className="h-6 w-6 text-emerald-500" />
                            </Card>
                            <Card className="p-4 flex items-center justify-between">
                                <div>
                                    <p className="text-[10px] font-black uppercase text-slate-400">Annual Energy</p>
                                    <p className="text-2xl font-black text-amber-600 mt-1">
                                        {esgData.summary?.totalAnnualKwh ?? 0} kWh
                                    </p>
                                </div>
                                <Zap className="h-6 w-6 text-amber-500" />
                            </Card>
                            <Card className="p-4 flex items-center justify-between">
                                <div>
                                    <p className="text-[10px] font-black uppercase text-slate-400">Carbon Footprint</p>
                                    <p className="text-2xl font-black text-slate-900 dark:text-white mt-1">
                                        {esgData.summary?.totalCarbonKgCo2 ?? 0} kg
                                    </p>
                                </div>
                                <AlertTriangle className="h-6 w-6 text-slate-400" />
                            </Card>
                            <Card className="p-4 flex items-center justify-between">
                                <div>
                                    <p className="text-[10px] font-black uppercase text-slate-400">Recycled / Refurb</p>
                                    <p className="text-2xl font-black text-emerald-600 mt-1">
                                        {esgData.summary?.recycledOrRefurbished ?? 0}
                                    </p>
                                </div>
                                <Recycle className="h-6 w-6 text-emerald-500" />
                            </Card>
                        </div>

                        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
                            <Card className="lg:col-span-4 p-5">
                                <h3 className="text-sm font-black uppercase mb-3">Record Device ESG</h3>
                                <form onSubmit={addEsg} className="space-y-3">
                                    <Input
                                        label="Asset Model"
                                        value={esgForm.assetModel}
                                        onChange={(e) => setEsgForm({ ...esgForm, assetModel: e.target.value })}
                                        required
                                    />
                                    <Input
                                        label="Annual Energy (kWh)"
                                        type="number"
                                        value={esgForm.annualKwh}
                                        onChange={(e) => setEsgForm({ ...esgForm, annualKwh: e.target.value })}
                                    />
                                    <Select
                                        label="End-of-Life Status"
                                        value={esgForm.eolStatus}
                                        onChange={(e) => setEsgForm({ ...esgForm, eolStatus: e.target.value })}
                                        options={[
                                            { value: 'active', label: 'Active' },
                                            { value: 'refurbished', label: 'Refurbished' },
                                            { value: 'recycled', label: 'Recycled' },
                                            { value: 'e_waste', label: 'E-Waste Disposed' },
                                        ]}
                                    />
                                    <Input
                                        label="Notes"
                                        value={esgForm.notes}
                                        onChange={(e) => setEsgForm({ ...esgForm, notes: e.target.value })}
                                    />
                                    <Button type="submit" variant="primary" className="w-full">
                                        Save ESG Record
                                    </Button>
                                </form>
                            </Card>

                            <Card className="lg:col-span-8 p-5 space-y-2.5">
                                <h3 className="text-sm font-black uppercase">Device Sustainability Ledger</h3>
                                {(esgData.items || []).map((e: any) => (
                                    <div
                                        key={e.id}
                                        className="flex items-center justify-between p-3 rounded-xl border border-slate-200 dark:border-slate-800 text-xs"
                                    >
                                        <div>
                                            <div className="flex items-center gap-2">
                                                <span className="font-bold">{e.assetModel}</span>
                                                <Badge variant={e.eolStatus === 'recycled' ? 'success' : 'neutral'}>
                                                    {e.eolStatus}
                                                </Badge>
                                            </div>
                                            <p className="text-slate-500">
                                                {e.annualKwh} kWh/yr • {e.carbonKgCo2} kg CO₂e
                                            </p>
                                        </div>
                                        <button
                                            onClick={async () => {
                                                await intelligenceApi.deleteEsg(e.id);
                                                loadAll();
                                            }}
                                            className="p-1.5 text-slate-400 hover:text-rose-500"
                                        >
                                            <Trash2 className="h-4 w-4" />
                                        </button>
                                    </div>
                                ))}
                            </Card>
                        </div>
                    </div>
                )}
            </div>
        </RouteGuard>
    );
}
