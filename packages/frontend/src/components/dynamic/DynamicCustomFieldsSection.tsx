'use client';

import React, { useEffect, useState } from 'react';
import { SlidersHorizontal } from 'lucide-react';
import {
    CustomFieldDefinition,
    DynamicEntityType,
    customFieldsApi,
} from '@/lib/api/dynamic';

interface DynamicCustomFieldsSectionProps {
    entityType: DynamicEntityType;
    recordId?: string | number | null;
    values: Record<string, any>;
    onChange: (nextValues: Record<string, any>) => void;
    previewDefinitions?: CustomFieldDefinition[];
}

export const DynamicCustomFieldsSection: React.FC<DynamicCustomFieldsSectionProps> = ({
    entityType,
    recordId,
    values,
    onChange,
    previewDefinitions,
}) => {
    const [definitions, setDefinitions] = useState<CustomFieldDefinition[]>(
        previewDefinitions || []
    );
    const [loading, setLoading] = useState(!previewDefinitions);

    useEffect(() => {
        if (previewDefinitions) {
            setDefinitions(previewDefinitions.filter((f) => f.isActive));
            setLoading(false);
            return;
        }

        let cancelled = false;
        const load = async () => {
            setLoading(true);
            try {
                const res = await customFieldsApi.listDefinitions(entityType, false);
                if (!cancelled && res?.status) {
                    const defs: CustomFieldDefinition[] = res.data || [];
                    setDefinitions(defs);

                    // Populate defaults for any unset keys
                    const seeded: Record<string, any> = { ...values };
                    defs.forEach((d) => {
                        if (seeded[d.fieldKey] === undefined && d.defaultValue) {
                            seeded[d.fieldKey] = d.defaultValue;
                        }
                    });
                    if (Object.keys(seeded).length !== Object.keys(values).length) {
                        onChange(seeded);
                    }
                }
            } catch (err) {
                console.error('Failed to load custom field definitions:', err);
            } finally {
                if (!cancelled) setLoading(false);
            }
        };

        load();
        return () => {
            cancelled = true;
        };
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [entityType, previewDefinitions]);

    useEffect(() => {
        if (previewDefinitions || !recordId) return;
        let cancelled = false;
        const loadValues = async () => {
            try {
                const res = await customFieldsApi.getValues(entityType, recordId);
                if (!cancelled && res?.status && res.data) {
                    onChange({ ...values, ...res.data });
                }
            } catch (err) {
                console.error('Failed to load custom field values:', err);
            }
        };
        loadValues();
        return () => {
            cancelled = true;
        };
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [entityType, recordId]);

    if (loading || definitions.length === 0) {
        return null;
    }

    const handleFieldChange = (key: string, val: any) => {
        onChange({ ...values, [key]: val });
    };

    return (
        <div className="p-4 rounded-2xl bg-indigo-50/40 dark:bg-indigo-950/20 border border-indigo-100 dark:border-indigo-900/40 space-y-3">
            <div className="flex items-center gap-2">
                <SlidersHorizontal className="h-3.5 w-3.5 text-indigo-600 dark:text-indigo-400" />
                <h4 className="text-[11px] font-black uppercase tracking-wider text-indigo-700 dark:text-indigo-300">
                    Custom Fields
                </h4>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                {definitions.map((field) => {
                    const val = values[field.fieldKey] ?? field.defaultValue ?? '';

                    if (field.fieldType === 'boolean') {
                        const checked = val === true || val === 'true';
                        return (
                            <label
                                key={field.fieldKey}
                                className="flex items-center justify-between px-3 py-2.5 rounded-xl bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 cursor-pointer"
                            >
                                <span className="text-xs font-bold text-slate-700 dark:text-slate-200">
                                    {field.label}
                                    {field.isRequired && <span className="text-rose-500 ml-1">*</span>}
                                </span>
                                <input
                                    type="checkbox"
                                    checked={checked}
                                    onChange={(e) => handleFieldChange(field.fieldKey, e.target.checked)}
                                    className="h-4 w-4 rounded border-slate-300 text-indigo-600 focus:ring-indigo-500"
                                />
                            </label>
                        );
                    }

                    if (field.fieldType === 'select') {
                        return (
                            <div key={field.fieldKey} className="space-y-1">
                                <label className="block text-xs font-bold text-slate-700 dark:text-slate-300">
                                    {field.label}
                                    {field.isRequired && <span className="text-rose-500 ml-1">*</span>}
                                </label>
                                <select
                                    value={String(val)}
                                    required={field.isRequired}
                                    onChange={(e) => handleFieldChange(field.fieldKey, e.target.value)}
                                    className="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 text-sm text-slate-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-indigo-500/20 focus:border-indigo-500"
                                >
                                    <option value="">{field.placeholder || `Select ${field.label}`}</option>
                                    {(field.options || []).map((opt) => (
                                        <option key={opt} value={opt}>
                                            {opt}
                                        </option>
                                    ))}
                                </select>
                            </div>
                        );
                    }

                    if (field.fieldType === 'textarea') {
                        return (
                            <div key={field.fieldKey} className="space-y-1 md:col-span-2">
                                <label className="block text-xs font-bold text-slate-700 dark:text-slate-300">
                                    {field.label}
                                    {field.isRequired && <span className="text-rose-500 ml-1">*</span>}
                                </label>
                                <textarea
                                    rows={2}
                                    value={String(val)}
                                    required={field.isRequired}
                                    placeholder={field.placeholder || ''}
                                    onChange={(e) => handleFieldChange(field.fieldKey, e.target.value)}
                                    className="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 text-sm text-slate-900 dark:text-white resize-none focus:outline-none focus:ring-2 focus:ring-indigo-500/20 focus:border-indigo-500"
                                />
                            </div>
                        );
                    }

                    return (
                        <div key={field.fieldKey} className="space-y-1">
                            <label className="block text-xs font-bold text-slate-700 dark:text-slate-300">
                                {field.label}
                                {field.isRequired && <span className="text-rose-500 ml-1">*</span>}
                            </label>
                            <input
                                type={field.fieldType}
                                value={String(val)}
                                required={field.isRequired}
                                placeholder={field.placeholder || ''}
                                onChange={(e) => handleFieldChange(field.fieldKey, e.target.value)}
                                className="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 text-sm text-slate-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-indigo-500/20 focus:border-indigo-500"
                            />
                        </div>
                    );
                })}
            </div>
        </div>
    );
};
