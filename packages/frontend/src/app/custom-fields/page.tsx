'use client';

import React, { useCallback, useEffect, useState } from 'react';
import {
    SlidersHorizontal,
    Plus,
    Edit2,
    Trash2,
    Eye,
    CheckCircle2,
    XCircle,
    Monitor,
    Users,
    Ticket,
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
import {
    CustomFieldDefinition,
    DynamicEntityType,
    DynamicFieldType,
    customFieldsApi,
} from '@/lib/api/dynamic';
import { DynamicCustomFieldsSection } from '@/components/dynamic/DynamicCustomFieldsSection';

const ENTITY_TABS: { id: DynamicEntityType; label: string; icon: any }[] = [
    { id: 'assets', label: 'Hardware Assets', icon: Monitor },
    { id: 'employees', label: 'Employees', icon: Users },
    { id: 'tickets', label: 'Support Tickets', icon: Ticket },
];

const FIELD_TYPES: { value: DynamicFieldType; label: string }[] = [
    { value: 'text', label: 'Text' },
    { value: 'number', label: 'Number' },
    { value: 'select', label: 'Dropdown (Select)' },
    { value: 'date', label: 'Date' },
    { value: 'boolean', label: 'Checkbox (Yes/No)' },
    { value: 'textarea', label: 'Multi-line Text' },
    { value: 'email', label: 'Email' },
    { value: 'url', label: 'URL' },
];

const emptyForm = {
    label: '',
    fieldKey: '',
    fieldType: 'text' as DynamicFieldType,
    optionsText: '',
    placeholder: '',
    defaultValue: '',
    isRequired: false,
    isActive: true,
    sortOrder: 0,
};

export default function CustomFieldsPage() {
    const [activeEntity, setActiveEntity] = useState<DynamicEntityType>('assets');
    const [fields, setFields] = useState<CustomFieldDefinition[]>([]);
    const [loading, setLoading] = useState(false);
    const [previewValues, setPreviewValues] = useState<Record<string, any>>({});

    const [isModalOpen, setIsModalOpen] = useState(false);
    const [editingField, setEditingField] = useState<CustomFieldDefinition | null>(null);
    const [form, setForm] = useState({ ...emptyForm });
    const [submitting, setSubmitting] = useState(false);

    const [deleteTarget, setDeleteTarget] = useState<CustomFieldDefinition | null>(null);
    const [deleting, setDeleting] = useState(false);

    const loadFields = useCallback(async () => {
        setLoading(true);
        try {
            const res = await customFieldsApi.listDefinitions(activeEntity, true);
            if (res?.status) {
                setFields(res.data || []);
            }
        } catch (err: any) {
            AlertMessages.getErrorMessage(err?.message || 'Failed to load custom fields');
        } finally {
            setLoading(false);
        }
    }, [activeEntity]);

    useEffect(() => {
        loadFields();
        setPreviewValues({});
    }, [loadFields]);

    const openCreate = () => {
        setEditingField(null);
        setForm({ ...emptyForm, sortOrder: fields.length });
        setIsModalOpen(true);
    };

    const openEdit = (field: CustomFieldDefinition) => {
        setEditingField(field);
        setForm({
            label: field.label,
            fieldKey: field.fieldKey,
            fieldType: field.fieldType,
            optionsText: (field.options || []).join(', '),
            placeholder: field.placeholder || '',
            defaultValue: field.defaultValue || '',
            isRequired: field.isRequired,
            isActive: field.isActive,
            sortOrder: field.sortOrder,
        });
        setIsModalOpen(true);
    };

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault();
        setSubmitting(true);
        try {
            const options =
                form.fieldType === 'select'
                    ? form.optionsText
                          .split(',')
                          .map((s) => s.trim())
                          .filter(Boolean)
                    : [];

            if (editingField) {
                const res = await customFieldsApi.updateDefinition(editingField.id, {
                    label: form.label,
                    fieldType: form.fieldType,
                    options,
                    placeholder: form.placeholder || null,
                    defaultValue: form.defaultValue || null,
                    isRequired: form.isRequired,
                    isActive: form.isActive,
                    sortOrder: Number(form.sortOrder) || 0,
                });
                if (res?.status) {
                    AlertMessages.getSuccessMessage('Custom field updated');
                    setIsModalOpen(false);
                    loadFields();
                } else {
                    AlertMessages.getErrorMessage(res?.message || 'Update failed');
                }
            } else {
                const res = await customFieldsApi.createDefinition({
                    entityType: activeEntity,
                    label: form.label,
                    fieldKey: form.fieldKey || undefined,
                    fieldType: form.fieldType,
                    options,
                    placeholder: form.placeholder || undefined,
                    defaultValue: form.defaultValue || undefined,
                    isRequired: form.isRequired,
                    isActive: form.isActive,
                    sortOrder: Number(form.sortOrder) || 0,
                });
                if (res?.status) {
                    AlertMessages.getSuccessMessage('Custom field created');
                    setIsModalOpen(false);
                    loadFields();
                } else {
                    AlertMessages.getErrorMessage(res?.message || 'Create failed');
                }
            }
        } catch (err: any) {
            AlertMessages.getErrorMessage(err?.message || 'Operation failed');
        } finally {
            setSubmitting(false);
        }
    };

    const toggleActive = async (field: CustomFieldDefinition) => {
        try {
            const res = await customFieldsApi.updateDefinition(field.id, {
                isActive: !field.isActive,
            });
            if (res?.status) {
                loadFields();
            }
        } catch (err: any) {
            AlertMessages.getErrorMessage(err?.message || 'Failed to toggle status');
        }
    };

    const confirmDelete = async () => {
        if (!deleteTarget) return;
        setDeleting(true);
        try {
            const res = await customFieldsApi.deleteDefinition(deleteTarget.id);
            if (res?.status) {
                AlertMessages.getSuccessMessage('Custom field deleted');
                setDeleteTarget(null);
                loadFields();
            } else {
                AlertMessages.getErrorMessage(res?.message || 'Delete failed');
            }
        } catch (err: any) {
            AlertMessages.getErrorMessage(err?.message || 'Delete failed');
        } finally {
            setDeleting(false);
        }
    };

    return (
        <RouteGuard requiredRoles={[UserRoleEnum.ADMIN, UserRoleEnum.SUPER_ADMIN]}>
            <div className="p-4 sm:p-6 lg:p-8 space-y-6">
                <PageHeader
                    title="Dynamic Custom Fields Studio"
                    description="Define custom schema fields for Assets, Employees & Tickets without code changes"
                    icon={<SlidersHorizontal className="h-6 w-6 text-indigo-600 dark:text-indigo-400" />}
                    actions={
                        <Button
                            variant="primary"
                            onClick={openCreate}
                            leftIcon={<Plus className="h-4 w-4" />}
                        >
                            Add Custom Field
                        </Button>
                    }
                />

                {/* Entity Selector Tabs */}
                <div className="flex flex-wrap gap-2">
                    {ENTITY_TABS.map((tab) => {
                        const Icon = tab.icon;
                        const active = activeEntity === tab.id;
                        return (
                            <button
                                key={tab.id}
                                onClick={() => setActiveEntity(tab.id)}
                                className={`flex items-center gap-2 px-4 py-2.5 rounded-xl text-xs font-black uppercase tracking-wider transition-all border ${
                                    active
                                        ? 'bg-indigo-600 text-white border-indigo-600 shadow-lg shadow-indigo-500/20'
                                        : 'bg-white dark:bg-slate-900 text-slate-600 dark:text-slate-300 border-slate-200 dark:border-slate-800 hover:border-indigo-300'
                                }`}
                            >
                                <Icon className="h-4 w-4" />
                                {tab.label}
                            </button>
                        );
                    })}
                </div>

                <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
                    {/* Definitions List */}
                    <div className="lg:col-span-7 space-y-3">
                        <Card className="p-5">
                            <div className="flex items-center justify-between mb-4">
                                <div>
                                    <h3 className="text-sm font-black uppercase tracking-tight text-slate-900 dark:text-white">
                                        Configured Fields ({fields.length})
                                    </h3>
                                    <p className="text-xs text-slate-500">
                                        Active fields automatically render inside {activeEntity} forms
                                    </p>
                                </div>
                            </div>

                            {loading ? (
                                <div className="space-y-3">
                                    {[1, 2, 3].map((i) => (
                                        <div
                                            key={i}
                                            className="h-16 rounded-xl bg-slate-100 dark:bg-slate-800 animate-pulse"
                                        />
                                    ))}
                                </div>
                            ) : fields.length === 0 ? (
                                <div className="text-center py-12 border-2 border-dashed border-slate-200 dark:border-slate-800 rounded-2xl">
                                    <SlidersHorizontal className="h-8 w-8 text-slate-300 mx-auto mb-2" />
                                    <p className="text-sm font-bold text-slate-600 dark:text-slate-300">
                                        No custom fields defined for {activeEntity}
                                    </p>
                                    <p className="text-xs text-slate-400 mt-1">
                                        Click &ldquo;Add Custom Field&rdquo; to extend the form schema.
                                    </p>
                                </div>
                            ) : (
                                <div className="space-y-2.5">
                                    {fields.map((field) => (
                                        <div
                                            key={field.id}
                                            className={`flex items-center justify-between p-3.5 rounded-2xl border transition-all ${
                                                field.isActive
                                                    ? 'bg-white dark:bg-slate-900 border-slate-200 dark:border-slate-800'
                                                    : 'bg-slate-50 dark:bg-slate-900/40 border-slate-100 dark:border-slate-800/50 opacity-65'
                                            }`}
                                        >
                                            <div className="space-y-1 min-w-0">
                                                <div className="flex items-center gap-2 flex-wrap">
                                                    <span className="text-sm font-bold text-slate-900 dark:text-white">
                                                        {field.label}
                                                    </span>
                                                    <Badge variant="primary">{field.fieldType}</Badge>
                                                    {field.isRequired && (
                                                        <Badge variant="error">Required</Badge>
                                                    )}
                                                </div>
                                                <div className="text-[11px] font-mono text-slate-500 flex items-center gap-3">
                                                    <span>key: {field.fieldKey}</span>
                                                    {field.fieldType === 'select' && (
                                                        <span>
                                                            options: {(field.options || []).join(', ') || 'none'}
                                                        </span>
                                                    )}
                                                </div>
                                            </div>

                                            <div className="flex items-center gap-1.5 shrink-0">
                                                <button
                                                    onClick={() => toggleActive(field)}
                                                    title={field.isActive ? 'Disable field' : 'Enable field'}
                                                    className="p-2 rounded-xl hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors"
                                                >
                                                    {field.isActive ? (
                                                        <CheckCircle2 className="h-4 w-4 text-emerald-500" />
                                                    ) : (
                                                        <XCircle className="h-4 w-4 text-slate-400" />
                                                    )}
                                                </button>
                                                <button
                                                    onClick={() => openEdit(field)}
                                                    className="p-2 rounded-xl text-slate-500 hover:text-indigo-600 hover:bg-indigo-50 dark:hover:bg-indigo-900/30 transition-colors"
                                                >
                                                    <Edit2 className="h-4 w-4" />
                                                </button>
                                                <button
                                                    onClick={() => setDeleteTarget(field)}
                                                    className="p-2 rounded-xl text-slate-500 hover:text-rose-600 hover:bg-rose-50 dark:hover:bg-rose-900/30 transition-colors"
                                                >
                                                    <Trash2 className="h-4 w-4" />
                                                </button>
                                            </div>
                                        </div>
                                    ))}
                                </div>
                            )}
                        </Card>
                    </div>

                    {/* Live Form Preview */}
                    <div className="lg:col-span-5">
                        <Card className="p-5 space-y-4">
                            <div className="flex items-center gap-2">
                                <Eye className="h-4 w-4 text-indigo-500" />
                                <h3 className="text-sm font-black uppercase tracking-tight text-slate-900 dark:text-white">
                                    Live Form Preview
                                </h3>
                            </div>
                            <p className="text-xs text-slate-500">
                                Interactive preview of how active custom fields appear inside {activeEntity} forms.
                            </p>

                            {fields.filter((f) => f.isActive).length === 0 ? (
                                <div className="p-6 rounded-2xl bg-slate-50 dark:bg-slate-800/40 text-center text-xs text-slate-400">
                                    Activate or add a field to preview it here.
                                </div>
                            ) : (
                                <>
                                    <DynamicCustomFieldsSection
                                        entityType={activeEntity}
                                        values={previewValues}
                                        onChange={setPreviewValues}
                                        previewDefinitions={fields}
                                    />
                                    <div className="p-3 rounded-xl bg-slate-900 text-slate-200 font-mono text-[11px] overflow-x-auto">
                                        <div className="text-slate-400 mb-1">Preview JSON Payload:</div>
                                        <pre>{JSON.stringify(previewValues, null, 2)}</pre>
                                    </div>
                                </>
                            )}
                        </Card>
                    </div>
                </div>

                {/* Create / Edit Field Modal */}
                <Modal
                    isOpen={isModalOpen}
                    onClose={() => setIsModalOpen(false)}
                    title={editingField ? 'Edit Custom Field' : 'Create Custom Field'}
                    size="lg"
                >
                    <form onSubmit={handleSubmit} className="p-5 space-y-4">
                        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                            <Input
                                label="Field Label"
                                value={form.label}
                                onChange={(e) => setForm({ ...form, label: e.target.value })}
                                placeholder="e.g. Cost Center"
                                required
                            />
                            <Input
                                label="Field Key (auto-generated if blank)"
                                value={form.fieldKey}
                                onChange={(e) => setForm({ ...form, fieldKey: e.target.value })}
                                placeholder="e.g. cost_center"
                                disabled={!!editingField}
                            />
                        </div>

                        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                            <Select
                                label="Field Type"
                                value={form.fieldType}
                                onChange={(e) =>
                                    setForm({ ...form, fieldType: e.target.value as DynamicFieldType })
                                }
                                options={FIELD_TYPES}
                            />
                            <Input
                                label="Sort Order"
                                type="number"
                                value={String(form.sortOrder)}
                                onChange={(e) =>
                                    setForm({ ...form, sortOrder: Number(e.target.value) || 0 })
                                }
                            />
                        </div>

                        {form.fieldType === 'select' && (
                            <Input
                                label="Dropdown Options (comma-separated)"
                                value={form.optionsText}
                                onChange={(e) => setForm({ ...form, optionsText: e.target.value })}
                                placeholder="Engineering, Finance, IT, Operations"
                                required
                            />
                        )}

                        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                            <Input
                                label="Placeholder"
                                value={form.placeholder}
                                onChange={(e) => setForm({ ...form, placeholder: e.target.value })}
                                placeholder="Optional hint text"
                            />
                            <Input
                                label="Default Value"
                                value={form.defaultValue}
                                onChange={(e) => setForm({ ...form, defaultValue: e.target.value })}
                                placeholder="Optional default"
                            />
                        </div>

                        <div className="flex items-center gap-6 pt-2">
                            <label className="flex items-center gap-2 text-xs font-bold text-slate-700 dark:text-slate-300 cursor-pointer">
                                <input
                                    type="checkbox"
                                    checked={form.isRequired}
                                    onChange={(e) => setForm({ ...form, isRequired: e.target.checked })}
                                    className="h-4 w-4 rounded border-slate-300 text-indigo-600"
                                />
                                Required field
                            </label>
                            <label className="flex items-center gap-2 text-xs font-bold text-slate-700 dark:text-slate-300 cursor-pointer">
                                <input
                                    type="checkbox"
                                    checked={form.isActive}
                                    onChange={(e) => setForm({ ...form, isActive: e.target.checked })}
                                    className="h-4 w-4 rounded border-slate-300 text-indigo-600"
                                />
                                Active
                            </label>
                        </div>

                        <div className="flex justify-end gap-3 pt-4 border-t border-slate-100 dark:border-slate-800">
                            <Button
                                type="button"
                                variant="outline"
                                onClick={() => setIsModalOpen(false)}
                            >
                                Cancel
                            </Button>
                            <Button type="submit" variant="primary" isLoading={submitting}>
                                {editingField ? 'Save Changes' : 'Create Field'}
                            </Button>
                        </div>
                    </form>
                </Modal>

                <DeleteConfirmDialog
                    isOpen={!!deleteTarget}
                    onClose={() => setDeleteTarget(null)}
                    onConfirm={confirmDelete}
                    itemName={deleteTarget?.label || 'custom field'}
                    isDeleting={deleting}
                />
            </div>
        </RouteGuard>
    );
}
