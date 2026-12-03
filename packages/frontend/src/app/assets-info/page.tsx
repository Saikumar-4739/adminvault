'use client';

import React, { useCallback, useEffect, useState } from 'react';
import {
    Package,
    Plus,
    Search,
    RefreshCw,
    Eye,
    Edit2,
    Trash2,
    ShieldCheck,
    Lock,
    CheckCircle2,
    Wrench,
} from 'lucide-react';
import { RouteGuard } from '@/components/auth/RouteGuard';
import { PageHeader } from '@/components/ui/PageHeader';
import { Card } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { Select } from '@/components/ui/Select';
import { Modal } from '@/components/ui/Modal';
import { Badge } from '@/components/ui/Badge';
import { DeleteConfirmDialog } from '@/components/ui/DeleteConfirmDialog';
import { UserRoleEnum } from '@bosvault/shared-models';
import { AlertMessages } from '@/lib/utils/AlertMessages';
import { useAuth } from '@/contexts/AuthContext';
import { DynamicCustomFieldsSection } from '@/components/dynamic/DynamicCustomFieldsSection';
import {
    AssetInfoItem,
    AssetLookups,
    assetsInfoApi,
    customFieldsApi,
} from '@/lib/api/dynamic';

const STATUS_OPTIONS = [
    { value: 'available', label: 'Available' },
    { value: 'in_use', label: 'In Use' },
    { value: 'maintenance', label: 'Maintenance' },
    { value: 'retired', label: 'Retired' },
];

const COMPLIANCE_OPTIONS = [
    { value: 'unknown', label: 'Unknown' },
    { value: 'compliant', label: 'Compliant' },
    { value: 'non_compliant', label: 'Non-Compliant' },
    { value: 'pending', label: 'Pending' },
];

const ENCRYPTION_OPTIONS = [
    { value: 'unknown', label: 'Unknown' },
    { value: 'encrypted', label: 'Encrypted' },
    { value: 'not_encrypted', label: 'Not Encrypted' },
    { value: 'not_applicable', label: 'N/A' },
];

const DEPRECIATION_OPTIONS = [
    { value: 'STRAIGHT_LINE', label: 'Straight Line' },
    { value: 'DECLINING', label: 'Declining Balance' },
];

const FALLBACK_ASSET_TYPES = [
    { id: 1, name: 'Laptop' },
    { id: 2, name: 'Desktop' },
    { id: 3, name: 'Monitor' },
    { id: 4, name: 'Mobile / Tablet' },
    { id: 5, name: 'Server / Network' },
];

const emptyForm = {
    companyId: '',
    deviceId: '1',
    deviceConfigId: '',
    model: '',
    serialNumber: '',
    boxNo: '',
    configuration: '',
    assignedToEmployeeId: '',
    previousUserEmployeeId: '',
    purchaseDate: '',
    warrantyExpiry: '',
    userAssignedDate: '',
    lastReturnDate: '',
    assetStatusEnum: 'available' as AssetInfoItem['assetStatusEnum'],
    complianceStatus: 'unknown',
    encryptionStatus: 'unknown',
    batteryLevel: '',
    storageAvailable: '',
    purchaseCost: '',
    currentValue: '',
    depreciationMethod: 'STRAIGHT_LINE' as 'STRAIGHT_LINE' | 'DECLINING',
    usefulLifeYears: '5',
    salvageValue: '0',
};

export default function AssetsInfoPage() {
    const { user } = useAuth();
    const [assets, setAssets] = useState<AssetInfoItem[]>([]);
    const [stats, setStats] = useState<any>(null);
    const [lookups, setLookups] = useState<AssetLookups>({
        companies: [],
        assetTypes: [],
        deviceConfigs: [],
        employees: [],
    });
    const [loading, setLoading] = useState(true);
    const [searchQuery, setSearchQuery] = useState('');
    const [statusFilter, setStatusFilter] = useState('');

    const [isFormOpen, setIsFormOpen] = useState(false);
    const [editingAsset, setEditingAsset] = useState<AssetInfoItem | null>(null);
    const [form, setForm] = useState({ ...emptyForm });
    const [customFieldValues, setCustomFieldValues] = useState<Record<string, any>>({});
    const [submitting, setSubmitting] = useState(false);

    const [viewingAsset, setViewingAsset] = useState<AssetInfoItem | null>(null);
    const [viewingCustomFields, setViewingCustomFields] = useState<Record<string, any>>({});

    const [deleteTarget, setDeleteTarget] = useState<AssetInfoItem | null>(null);
    const [deleting, setDeleting] = useState(false);

    const loadData = useCallback(async () => {
        setLoading(true);
        try {
            const [listRes, statsRes, lookupsRes] = await Promise.all([
                assetsInfoApi.list({
                    search: searchQuery || undefined,
                    status: statusFilter || undefined,
                }),
                assetsInfoApi.stats(),
                assetsInfoApi.lookups(),
            ]);
            if (listRes?.status) {
                setAssets(listRes.data || []);
            }
            if (statsRes?.status) {
                setStats(statsRes.data);
            }
            if (lookupsRes?.status && lookupsRes.data) {
                setLookups(lookupsRes.data);
            }
        } catch (err: any) {
            AlertMessages.getErrorMessage(err?.message || 'Failed to load assets info');
        } finally {
            setLoading(false);
        }
    }, [searchQuery, statusFilter]);

    useEffect(() => {
        loadData();
    }, [loadData]);

    const assetTypeOptions = (
        lookups.assetTypes.length > 0 ? lookups.assetTypes : FALLBACK_ASSET_TYPES
    ).map((t) => ({ value: String(t.id), label: t.name }));

    const companyOptions = [
        ...(lookups.companies.length > 0
            ? lookups.companies.map((c) => ({ value: String(c.id), label: c.name }))
            : [{ value: String(user?.companyId || 1), label: `Company #${user?.companyId || 1}` }]),
    ];

    const openCreate = () => {
        setEditingAsset(null);
        setForm({
            ...emptyForm,
            companyId: String(lookups.companies[0]?.id || user?.companyId || 1),
            deviceId: assetTypeOptions[0]?.value || '1',
            purchaseDate: new Date().toISOString().slice(0, 10),
        });
        setCustomFieldValues({});
        setIsFormOpen(true);
    };

    const openEdit = (asset: AssetInfoItem) => {
        setEditingAsset(asset);
        setForm({
            companyId: String(asset.companyId || lookups.companies[0]?.id || user?.companyId || 1),
            deviceId: String(asset.deviceId || 1),
            deviceConfigId: asset.deviceConfigId ? String(asset.deviceConfigId) : '',
            model: asset.model || '',
            serialNumber: asset.serialNumber || '',
            boxNo: asset.boxNo || '',
            configuration: asset.configuration || '',
            assignedToEmployeeId: asset.assignedToEmployeeId
                ? String(asset.assignedToEmployeeId)
                : '',
            previousUserEmployeeId: asset.previousUserEmployeeId
                ? String(asset.previousUserEmployeeId)
                : '',
            purchaseDate: asset.purchaseDate ? String(asset.purchaseDate).slice(0, 10) : '',
            warrantyExpiry: asset.warrantyExpiry ? String(asset.warrantyExpiry).slice(0, 10) : '',
            userAssignedDate: asset.userAssignedDate
                ? String(asset.userAssignedDate).slice(0, 10)
                : '',
            lastReturnDate: asset.lastReturnDate
                ? String(asset.lastReturnDate).slice(0, 10)
                : '',
            assetStatusEnum: asset.assetStatusEnum || 'available',
            complianceStatus: asset.complianceStatus || 'unknown',
            encryptionStatus: asset.encryptionStatus || 'unknown',
            batteryLevel: asset.batteryLevel != null ? String(asset.batteryLevel) : '',
            storageAvailable: asset.storageAvailable || '',
            purchaseCost: asset.purchaseCost != null ? String(asset.purchaseCost) : '',
            currentValue: asset.currentValue != null ? String(asset.currentValue) : '',
            depreciationMethod: asset.depreciationMethod || 'STRAIGHT_LINE',
            usefulLifeYears: asset.usefulLifeYears != null ? String(asset.usefulLifeYears) : '5',
            salvageValue: asset.salvageValue != null ? String(asset.salvageValue) : '0',
        });
        setCustomFieldValues({});
        setIsFormOpen(true);
    };

    const openView = async (asset: AssetInfoItem) => {
        setViewingAsset(asset);
        setViewingCustomFields({});
        try {
            const res = await customFieldsApi.getValues('assets', asset.id);
            if (res?.status && res.data) {
                setViewingCustomFields(res.data);
            }
        } catch {
            // optional custom fields
        }
    };

    const handleDeviceConfigChange = (configId: string) => {
        const selected = lookups.deviceConfigs.find((dc) => String(dc.id) === configId);
        setForm((prev) => ({
            ...prev,
            deviceConfigId: configId,
            model: selected?.model && !prev.model ? selected.model : prev.model,
            configuration:
                selected?.configuration && !prev.configuration
                    ? selected.configuration
                    : prev.configuration,
            storageAvailable:
                selected?.storage && !prev.storageAvailable
                    ? selected.storage
                    : prev.storageAvailable,
        }));
    };

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault();
        setSubmitting(true);
        try {
            const payload = {
                companyId: form.companyId ? Number(form.companyId) : user?.companyId || 1,
                deviceId: form.deviceId ? Number(form.deviceId) : 1,
                deviceConfigId: form.deviceConfigId ? Number(form.deviceConfigId) : null,
                model: form.model.trim() || null,
                serialNumber: form.serialNumber.trim(),
                boxNo: form.boxNo.trim() || null,
                configuration: form.configuration.trim() || null,
                assignedToEmployeeId: form.assignedToEmployeeId
                    ? Number(form.assignedToEmployeeId)
                    : null,
                previousUserEmployeeId: form.previousUserEmployeeId
                    ? Number(form.previousUserEmployeeId)
                    : null,
                purchaseDate: form.purchaseDate || null,
                warrantyExpiry: form.warrantyExpiry || null,
                userAssignedDate: form.userAssignedDate || null,
                lastReturnDate: form.lastReturnDate || null,
                assetStatusEnum: form.assetStatusEnum,
                complianceStatus: form.complianceStatus,
                encryptionStatus: form.encryptionStatus,
                batteryLevel: form.batteryLevel !== '' ? Number(form.batteryLevel) : null,
                storageAvailable: form.storageAvailable.trim() || null,
                purchaseCost: form.purchaseCost !== '' ? Number(form.purchaseCost) : 0,
                currentValue:
                    form.currentValue !== ''
                        ? Number(form.currentValue)
                        : form.purchaseCost !== ''
                        ? Number(form.purchaseCost)
                        : 0,
                depreciationMethod: form.depreciationMethod,
                usefulLifeYears: form.usefulLifeYears ? Number(form.usefulLifeYears) : 5,
                salvageValue: form.salvageValue !== '' ? Number(form.salvageValue) : 0,
            };

            const res = editingAsset
                ? await assetsInfoApi.update(editingAsset.id, payload)
                : await assetsInfoApi.create(payload);

            if (res?.status) {
                const savedId = editingAsset?.id || res.data?.id;
                if (savedId && Object.keys(customFieldValues).length > 0) {
                    await customFieldsApi
                        .upsertValues('assets', savedId, customFieldValues, payload.companyId)
                        .catch(() => {});
                }
                AlertMessages.getSuccessMessage(
                    editingAsset ? 'Asset updated successfully' : 'Asset created successfully'
                );
                setIsFormOpen(false);
                loadData();
            } else {
                AlertMessages.getErrorMessage(res?.message || 'Operation failed');
            }
        } catch (err: any) {
            AlertMessages.getErrorMessage(err?.message || 'Operation failed');
        } finally {
            setSubmitting(false);
        }
    };

    const confirmDelete = async () => {
        if (!deleteTarget) return;
        setDeleting(true);
        try {
            const res = await assetsInfoApi.remove(deleteTarget.id);
            if (res?.status) {
                AlertMessages.getSuccessMessage('Asset deleted successfully');
                setDeleteTarget(null);
                loadData();
            } else {
                AlertMessages.getErrorMessage(res?.message || 'Delete failed');
            }
        } catch (err: any) {
            AlertMessages.getErrorMessage(err?.message || 'Delete failed');
        } finally {
            setDeleting(false);
        }
    };

    const statusBadge = (status: string) => {
        if (status === 'available') return 'success';
        if (status === 'in_use') return 'primary';
        if (status === 'maintenance') return 'warning';
        return 'neutral';
    };

    return (
        <RouteGuard
            requiredRoles={[
                UserRoleEnum.ADMIN,
                UserRoleEnum.SUPER_ADMIN,
                UserRoleEnum.MANAGER,
                UserRoleEnum.SUPPORT_ADMIN,
            ]}
        >
            <div className="p-4 sm:p-6 lg:p-8 space-y-6">
                <PageHeader
                    title="Assets Info Directory"
                    description="Hardware inventory, assignments, security posture, depreciation, and custom fields"
                    icon={<Package className="h-6 w-6 text-indigo-600 dark:text-indigo-400" />}
                    actions={
                        <div className="flex items-center gap-2">
                            <Button
                                variant="outline"
                                onClick={loadData}
                                leftIcon={<RefreshCw className="h-4 w-4" />}
                            >
                                Refresh
                            </Button>
                            <Button
                                variant="primary"
                                onClick={openCreate}
                                leftIcon={<Plus className="h-4 w-4" />}
                            >
                                Add Asset Info
                            </Button>
                        </div>
                    }
                />

                {/* Stats Row */}
                <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
                    <Card className="p-4 flex items-center justify-between">
                        <div>
                            <p className="text-[11px] font-black uppercase tracking-wider text-slate-400">
                                Total Assets
                            </p>
                            <p className="text-2xl font-black text-slate-900 dark:text-white mt-1">
                                {stats?.total ?? assets.length}
                            </p>
                        </div>
                        <Package className="h-6 w-6 text-indigo-500" />
                    </Card>
                    <Card className="p-4 flex items-center justify-between">
                        <div>
                            <p className="text-[11px] font-black uppercase tracking-wider text-slate-400">
                                Available
                            </p>
                            <p className="text-2xl font-black text-emerald-600 dark:text-emerald-400 mt-1">
                                {stats?.available ?? 0}
                            </p>
                        </div>
                        <CheckCircle2 className="h-6 w-6 text-emerald-500" />
                    </Card>
                    <Card className="p-4 flex items-center justify-between">
                        <div>
                            <p className="text-[11px] font-black uppercase tracking-wider text-slate-400">
                                In Use / Maintenance
                            </p>
                            <p className="text-2xl font-black text-blue-600 dark:text-blue-400 mt-1">
                                {(stats?.inUse ?? 0) + (stats?.maintenance ?? 0)}
                            </p>
                        </div>
                        <Wrench className="h-6 w-6 text-blue-500" />
                    </Card>
                    <Card className="p-4 flex items-center justify-between">
                        <div>
                            <p className="text-[11px] font-black uppercase tracking-wider text-slate-400">
                                Encrypted
                            </p>
                            <p className="text-2xl font-black text-violet-600 dark:text-violet-400 mt-1">
                                {stats?.encrypted ?? 0}
                            </p>
                        </div>
                        <Lock className="h-6 w-6 text-violet-500" />
                    </Card>
                </div>

                {/* Search & Filters */}
                <Card className="p-4 flex flex-col sm:flex-row gap-3">
                    <div className="relative flex-1">
                        <Search className="h-4 w-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
                        <input
                            type="text"
                            value={searchQuery}
                            onChange={(e) => setSearchQuery(e.target.value)}
                            placeholder="Search by model, serial number, box no, or specs..."
                            className="w-full pl-10 pr-4 py-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
                        />
                    </div>
                    <select
                        value={statusFilter}
                        onChange={(e) => setStatusFilter(e.target.value)}
                        className="px-3.5 py-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm font-semibold"
                    >
                        <option value="">All Statuses</option>
                        {STATUS_OPTIONS.map((opt) => (
                            <option key={opt.value} value={opt.value}>
                                {opt.label}
                            </option>
                        ))}
                    </select>
                </Card>

                {/* Table */}
                <Card className="overflow-hidden">
                    <div className="overflow-x-auto">
                        <table className="w-full text-left border-collapse">
                            <thead>
                                <tr className="border-b border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-900/60 text-[10px] font-black uppercase tracking-wider text-slate-500">
                                    <th className="py-3 px-4">Asset & Company</th>
                                    <th className="py-3 px-4">Serial Number</th>
                                    <th className="py-3 px-4">Status</th>
                                    <th className="py-3 px-4">Assigned To</th>
                                    <th className="py-3 px-4">Security</th>
                                    <th className="py-3 px-4 text-right">Actions</th>
                                </tr>
                            </thead>
                            <tbody className="divide-y divide-slate-100 dark:divide-slate-800/70 text-xs">
                                {loading ? (
                                    <tr>
                                        <td colSpan={6} className="py-10 text-center text-slate-400">
                                            Loading assets info...
                                        </td>
                                    </tr>
                                ) : assets.length === 0 ? (
                                    <tr>
                                        <td colSpan={6} className="py-12 text-center text-slate-400">
                                            No asset records found. Click &ldquo;Add Asset Info&rdquo; to add one.
                                        </td>
                                    </tr>
                                ) : (
                                    assets.map((asset) => (
                                        <tr
                                            key={asset.id}
                                            className="hover:bg-slate-50 dark:hover:bg-slate-800/40 transition-colors"
                                        >
                                            <td className="py-3 px-4">
                                                <p className="font-bold text-slate-900 dark:text-white">
                                                    {asset.model || 'Unnamed Asset'}
                                                </p>
                                                <p className="text-[11px] text-slate-500 truncate max-w-xs">
                                                    {[asset.companyName, asset.assetTypeName, asset.configuration]
                                                        .filter(Boolean)
                                                        .join(' • ') || '—'}
                                                </p>
                                            </td>
                                            <td className="py-3 px-4 font-mono text-[11px] text-slate-600 dark:text-slate-300">
                                                {asset.serialNumber}
                                            </td>
                                            <td className="py-3 px-4">
                                                <Badge variant={statusBadge(asset.assetStatusEnum)}>
                                                    {asset.assetStatusEnum.replace('_', ' ')}
                                                </Badge>
                                            </td>
                                            <td className="py-3 px-4 text-slate-600 dark:text-slate-300">
                                                {asset.assignedToName || (
                                                    <span className="text-slate-400">Unassigned</span>
                                                )}
                                            </td>
                                            <td className="py-3 px-4">
                                                <div className="flex items-center gap-1.5">
                                                    <ShieldCheck className="h-3.5 w-3.5 text-slate-400" />
                                                    <span className="capitalize">
                                                        {(asset.complianceStatus || 'unknown').replace('_', ' ')}
                                                    </span>
                                                </div>
                                            </td>
                                            <td className="py-3 px-4 text-right">
                                                <div className="inline-flex items-center gap-1">
                                                    <button
                                                        onClick={() => openView(asset)}
                                                        className="p-1.5 rounded-lg text-slate-500 hover:text-indigo-600 hover:bg-indigo-50 dark:hover:bg-indigo-900/30"
                                                        title="View details"
                                                    >
                                                        <Eye className="h-4 w-4" />
                                                    </button>
                                                    <button
                                                        onClick={() => openEdit(asset)}
                                                        className="p-1.5 rounded-lg text-slate-500 hover:text-indigo-600 hover:bg-indigo-50 dark:hover:bg-indigo-900/30"
                                                        title="Edit"
                                                    >
                                                        <Edit2 className="h-4 w-4" />
                                                    </button>
                                                    <button
                                                        onClick={() => setDeleteTarget(asset)}
                                                        className="p-1.5 rounded-lg text-slate-500 hover:text-rose-600 hover:bg-rose-50 dark:hover:bg-rose-900/30"
                                                        title="Delete"
                                                    >
                                                        <Trash2 className="h-4 w-4" />
                                                    </button>
                                                </div>
                                            </td>
                                        </tr>
                                    ))
                                )}
                            </tbody>
                        </table>
                    </div>
                </Card>

                {/* Create / Edit Modal */}
                <Modal
                    isOpen={isFormOpen}
                    onClose={() => setIsFormOpen(false)}
                    title={editingAsset ? 'Edit Asset Info' : 'Add Asset Info'}
                    size="2xl"
                >
                    <form onSubmit={handleSubmit} className="p-5 space-y-5 max-h-[80vh] overflow-y-auto">
                        {/* Section 1: Organization & Classification */}
                        <div className="space-y-3">
                            <h4 className="text-[11px] font-black uppercase tracking-wider text-slate-400">
                                Organization & Device Classification
                            </h4>
                            <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
                                <Select
                                    label="Company"
                                    value={form.companyId}
                                    onChange={(e) => setForm({ ...form, companyId: e.target.value })}
                                    options={companyOptions}
                                    required
                                />
                                <Select
                                    label="Asset Type"
                                    value={form.deviceId}
                                    onChange={(e) => setForm({ ...form, deviceId: e.target.value })}
                                    options={assetTypeOptions}
                                    required
                                />
                                <Select
                                    label="Device Configuration"
                                    value={form.deviceConfigId}
                                    onChange={(e) => handleDeviceConfigChange(e.target.value)}
                                    options={[
                                        { value: '', label: 'Custom / None' },
                                        ...lookups.deviceConfigs.map((dc) => ({
                                            value: String(dc.id),
                                            label: dc.name,
                                        })),
                                    ]}
                                />
                            </div>
                        </div>

                        {/* Section 2: Hardware Identity */}
                        <div className="space-y-3">
                            <h4 className="text-[11px] font-black uppercase tracking-wider text-slate-400">
                                Hardware Identity & Specs
                            </h4>
                            <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
                                <Input
                                    label="Model"
                                    value={form.model}
                                    onChange={(e) => setForm({ ...form, model: e.target.value })}
                                    placeholder="e.g. MacBook Pro 16"
                                    required
                                />
                                <Input
                                    label="Serial Number / Service Tag"
                                    value={form.serialNumber}
                                    onChange={(e) => setForm({ ...form, serialNumber: e.target.value })}
                                    placeholder="e.g. C02XK123JGH5"
                                    required
                                />
                                <Input
                                    label="Box / Storage Location"
                                    value={form.boxNo}
                                    onChange={(e) => setForm({ ...form, boxNo: e.target.value })}
                                    placeholder="e.g. RACK-B2"
                                />
                            </div>
                            <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
                                <Input
                                    label="Storage Available"
                                    value={form.storageAvailable}
                                    onChange={(e) =>
                                        setForm({ ...form, storageAvailable: e.target.value })
                                    }
                                    placeholder="e.g. 512 GB"
                                />
                                <Input
                                    label="Battery Health (%)"
                                    type="number"
                                    min={0}
                                    max={100}
                                    value={form.batteryLevel}
                                    onChange={(e) => setForm({ ...form, batteryLevel: e.target.value })}
                                    placeholder="0 - 100"
                                />
                                <Select
                                    label="Status"
                                    value={form.assetStatusEnum}
                                    onChange={(e) =>
                                        setForm({
                                            ...form,
                                            assetStatusEnum: e.target
                                                .value as AssetInfoItem['assetStatusEnum'],
                                        })
                                    }
                                    options={STATUS_OPTIONS}
                                />
                            </div>
                        </div>

                        {/* Section 3: Assignment & Security */}
                        <div className="space-y-3">
                            <h4 className="text-[11px] font-black uppercase tracking-wider text-slate-400">
                                Assignment & Security Posture
                            </h4>
                            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                                <Select
                                    label="Assigned Employee"
                                    value={form.assignedToEmployeeId}
                                    onChange={(e) =>
                                        setForm({
                                            ...form,
                                            assignedToEmployeeId: e.target.value,
                                            assetStatusEnum:
                                                e.target.value && form.assetStatusEnum === 'available'
                                                    ? 'in_use'
                                                    : form.assetStatusEnum,
                                        })
                                    }
                                    options={[
                                        { value: '', label: 'Unassigned (In Store)' },
                                        ...lookups.employees.map((emp) => ({
                                            value: String(emp.id),
                                            label: `${emp.fullName} (${emp.email})`,
                                        })),
                                    ]}
                                />
                                <Input
                                    label="Assigned Date"
                                    type="date"
                                    value={form.userAssignedDate}
                                    onChange={(e) =>
                                        setForm({ ...form, userAssignedDate: e.target.value })
                                    }
                                />
                            </div>
                            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                                <Select
                                    label="Compliance Status"
                                    value={form.complianceStatus}
                                    onChange={(e) =>
                                        setForm({ ...form, complianceStatus: e.target.value })
                                    }
                                    options={COMPLIANCE_OPTIONS}
                                />
                                <Select
                                    label="Encryption Status"
                                    value={form.encryptionStatus}
                                    onChange={(e) =>
                                        setForm({ ...form, encryptionStatus: e.target.value })
                                    }
                                    options={ENCRYPTION_OPTIONS}
                                />
                            </div>
                        </div>

                        {/* Section 4: Lifecycle & Financials */}
                        <div className="space-y-3">
                            <h4 className="text-[11px] font-black uppercase tracking-wider text-slate-400">
                                Lifecycle & Financials
                            </h4>
                            <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
                                <Input
                                    label="Purchase Date"
                                    type="date"
                                    value={form.purchaseDate}
                                    onChange={(e) => setForm({ ...form, purchaseDate: e.target.value })}
                                />
                                <Input
                                    label="Warranty Expiry"
                                    type="date"
                                    value={form.warrantyExpiry}
                                    onChange={(e) =>
                                        setForm({ ...form, warrantyExpiry: e.target.value })
                                    }
                                />
                                <Input
                                    label="Purchase Cost"
                                    type="number"
                                    step="0.01"
                                    min={0}
                                    value={form.purchaseCost}
                                    onChange={(e) => setForm({ ...form, purchaseCost: e.target.value })}
                                    placeholder="0.00"
                                />
                            </div>
                            <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
                                <Select
                                    label="Depreciation Method"
                                    value={form.depreciationMethod}
                                    onChange={(e) =>
                                        setForm({
                                            ...form,
                                            depreciationMethod: e.target.value as
                                                | 'STRAIGHT_LINE'
                                                | 'DECLINING',
                                        })
                                    }
                                    options={DEPRECIATION_OPTIONS}
                                />
                                <Input
                                    label="Useful Life (Years)"
                                    type="number"
                                    min={1}
                                    max={50}
                                    value={form.usefulLifeYears}
                                    onChange={(e) =>
                                        setForm({ ...form, usefulLifeYears: e.target.value })
                                    }
                                />
                                <Input
                                    label="Salvage Value"
                                    type="number"
                                    step="0.01"
                                    min={0}
                                    value={form.salvageValue}
                                    onChange={(e) => setForm({ ...form, salvageValue: e.target.value })}
                                />
                            </div>
                        </div>

                        <div>
                            <label className="block text-xs font-bold text-slate-700 dark:text-slate-300 mb-1">
                                Configuration Details
                            </label>
                            <textarea
                                rows={2}
                                value={form.configuration}
                                onChange={(e) => setForm({ ...form, configuration: e.target.value })}
                                placeholder="CPU, RAM, Storage, OS, accessories..."
                                className="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 text-sm resize-none"
                            />
                        </div>

                        <DynamicCustomFieldsSection
                            entityType="assets"
                            recordId={editingAsset?.id}
                            values={customFieldValues}
                            onChange={setCustomFieldValues}
                        />

                        <div className="flex justify-end gap-2 pt-3 border-t border-slate-100 dark:border-slate-800">
                            <Button
                                type="button"
                                variant="outline"
                                onClick={() => setIsFormOpen(false)}
                            >
                                Cancel
                            </Button>
                            <Button type="submit" variant="primary" isLoading={submitting}>
                                {editingAsset ? 'Save Changes' : 'Create Asset'}
                            </Button>
                        </div>
                    </form>
                </Modal>

                {/* View Modal */}
                <Modal
                    isOpen={!!viewingAsset}
                    onClose={() => setViewingAsset(null)}
                    title={
                        viewingAsset
                            ? `Asset: ${viewingAsset.model || viewingAsset.serialNumber}`
                            : 'Asset Details'
                    }
                    size="lg"
                >
                    {viewingAsset && (
                        <div className="p-5 space-y-4 text-xs">
                            <div className="grid grid-cols-2 sm:grid-cols-3 gap-3">
                                <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/50">
                                    <p className="text-[10px] font-black uppercase text-slate-400">Company</p>
                                    <p className="font-bold mt-0.5">{viewingAsset.companyName || `Company #${viewingAsset.companyId || 1}`}</p>
                                </div>
                                <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/50">
                                    <p className="text-[10px] font-black uppercase text-slate-400">Serial Number</p>
                                    <p className="font-mono font-bold mt-0.5">{viewingAsset.serialNumber}</p>
                                </div>
                                <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/50">
                                    <p className="text-[10px] font-black uppercase text-slate-400">Status</p>
                                    <p className="font-bold capitalize mt-0.5">{viewingAsset.assetStatusEnum.replace('_', ' ')}</p>
                                </div>
                                <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/50">
                                    <p className="text-[10px] font-black uppercase text-slate-400">Assigned To</p>
                                    <p className="font-bold mt-0.5">{viewingAsset.assignedToName || 'Unassigned'}</p>
                                </div>
                                <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/50">
                                    <p className="text-[10px] font-black uppercase text-slate-400">Purchase Cost</p>
                                    <p className="font-bold mt-0.5">${Number(viewingAsset.purchaseCost || 0).toLocaleString()}</p>
                                </div>
                                <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/50">
                                    <p className="text-[10px] font-black uppercase text-slate-400">Warranty Expiry</p>
                                    <p className="font-bold mt-0.5">{viewingAsset.warrantyExpiry || '—'}</p>
                                </div>
                                <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/50">
                                    <p className="text-[10px] font-black uppercase text-slate-400">Compliance</p>
                                    <p className="font-bold capitalize mt-0.5">{(viewingAsset.complianceStatus || 'unknown').replace('_', ' ')}</p>
                                </div>
                                <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/50">
                                    <p className="text-[10px] font-black uppercase text-slate-400">Encryption</p>
                                    <p className="font-bold capitalize mt-0.5">{(viewingAsset.encryptionStatus || 'unknown').replace('_', ' ')}</p>
                                </div>
                                <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/50">
                                    <p className="text-[10px] font-black uppercase text-slate-400">Storage / Battery</p>
                                    <p className="font-bold mt-0.5">
                                        {viewingAsset.storageAvailable || '—'}
                                        {viewingAsset.batteryLevel != null ? ` • ${viewingAsset.batteryLevel}%` : ''}
                                    </p>
                                </div>
                            </div>
                            {viewingAsset.configuration && (
                                <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/50">
                                    <p className="text-[10px] font-black uppercase text-slate-400 mb-1">Configuration</p>
                                    <p>{viewingAsset.configuration}</p>
                                </div>
                            )}
                            {Object.keys(viewingCustomFields).length > 0 && (
                                <div className="p-3 rounded-xl bg-indigo-50/50 dark:bg-indigo-950/20 border border-indigo-100 dark:border-indigo-900/40">
                                    <p className="text-[10px] font-black uppercase text-indigo-600 dark:text-indigo-400 mb-2">
                                        Custom Fields
                                    </p>
                                    <div className="grid grid-cols-2 gap-2">
                                        {Object.entries(viewingCustomFields).map(([k, v]) => (
                                            <div key={k}>
                                                <span className="text-slate-400">{k}: </span>
                                                <span className="font-bold">{String(v)}</span>
                                            </div>
                                        ))}
                                    </div>
                                </div>
                            )}
                        </div>
                    )}
                </Modal>

                <DeleteConfirmDialog
                    isOpen={!!deleteTarget}
                    onClose={() => setDeleteTarget(null)}
                    onConfirm={confirmDelete}
                    itemName={deleteTarget?.serialNumber || 'asset'}
                    isDeleting={deleting}
                />
            </div>
        </RouteGuard>
    );
}
