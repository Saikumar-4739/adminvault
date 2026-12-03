'use client';

import React, { useCallback, useEffect, useMemo, useState } from 'react';
import {
    ShieldCheck,
    Save,
    RotateCcw,
    Plus,
    Trash2,
    CheckSquare,
    Square,
} from 'lucide-react';
import { RouteGuard } from '@/components/auth/RouteGuard';
import { PageHeader } from '@/components/ui/PageHeader';
import { Card } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';
import { Badge } from '@/components/ui/Badge';
import { Input } from '@/components/ui/Input';
import { Modal } from '@/components/ui/Modal';
import { UserRoleEnum } from '@bosvault/shared-models';
import { AlertMessages } from '@/lib/utils/AlertMessages';
import { useAuth } from '@/contexts/AuthContext';
import { RoleMenuConfigItem, roleMenusApi } from '@/lib/api/dynamic';

const PERM_KEYS = ['read', 'create', 'update', 'delete'] as const;

export default function RolePermissionsPage() {
    const { user, updateMenus } = useAuth();
    const [rolesData, setRolesData] = useState<RoleMenuConfigItem[]>([]);
    const [catalog, setCatalog] = useState<any[]>([]);
    const [selectedRole, setSelectedRole] = useState<string>('admin');
    const [editableMenus, setEditableMenus] = useState<any[]>([]);
    const [loading, setLoading] = useState(true);
    const [saving, setSaving] = useState(false);

    const [isAddModalOpen, setIsAddModalOpen] = useState(false);
    const [newItem, setNewItem] = useState({
        groupKey: 'main',
        key: '',
        label: '',
        icon: 'LayoutGrid',
    });

    const fetchAll = useCallback(async () => {
        setLoading(true);
        try {
            const res = await roleMenusApi.getAll();
            if (res?.status && res.data) {
                const list: RoleMenuConfigItem[] = res.data.roles || [];
                setRolesData(list);
                setCatalog(res.data.catalog || []);
                const current = list.find((r) => r.role === selectedRole) || list[0];
                if (current) {
                    setSelectedRole(current.role);
                    setEditableMenus(JSON.parse(JSON.stringify(current.menus || [])));
                }
            }
        } catch (err: any) {
            AlertMessages.getErrorMessage(err?.message || 'Failed to load role menus');
        } finally {
            setLoading(false);
        }
    }, [selectedRole]);

    useEffect(() => {
        fetchAll();
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, []);

    const handleSelectRole = (role: string) => {
        setSelectedRole(role);
        const found = rolesData.find((r) => r.role === role);
        setEditableMenus(JSON.parse(JSON.stringify(found?.menus || [])));
    };

    const currentRoleInfo = useMemo(
        () => rolesData.find((r) => r.role === selectedRole),
        [rolesData, selectedRole]
    );

    const toggleCatalogGroup = (catalogGroup: any) => {
        const exists = editableMenus.some((g) => g.key === catalogGroup.key);
        if (exists) {
            setEditableMenus((prev) => prev.filter((g) => g.key !== catalogGroup.key));
        } else {
            const cloned = JSON.parse(JSON.stringify(catalogGroup));
            cloned.permissions = cloned.permissions || {
                create: false,
                read: true,
                update: false,
                delete: false,
            };
            cloned.children = (cloned.children || []).map((c: any) => ({
                ...c,
                permissions: c.permissions || {
                    create: false,
                    read: true,
                    update: false,
                    delete: false,
                },
            }));
            setEditableMenus((prev) => [...prev, cloned]);
        }
    };

    const toggleChildItem = (groupKey: string, catalogChild: any) => {
        setEditableMenus((prev) =>
            prev.map((group) => {
                if (group.key !== groupKey) return group;
                const children = group.children || [];
                const exists = children.some((c: any) => c.key === catalogChild.key);
                if (exists) {
                    return {
                        ...group,
                        children: children.filter((c: any) => c.key !== catalogChild.key),
                    };
                }
                return {
                    ...group,
                    children: [
                        ...children,
                        {
                            ...JSON.parse(JSON.stringify(catalogChild)),
                            permissions: {
                                create: false,
                                read: true,
                                update: false,
                                delete: false,
                            },
                        },
                    ],
                };
            })
        );
    };

    const togglePermission = (
        groupKey: string,
        childKey: string | null,
        perm: (typeof PERM_KEYS)[number]
    ) => {
        setEditableMenus((prev) =>
            prev.map((group) => {
                if (group.key !== groupKey) return group;
                if (!childKey) {
                    const perms = group.permissions || {};
                    return { ...group, permissions: { ...perms, [perm]: !perms[perm] } };
                }
                return {
                    ...group,
                    children: (group.children || []).map((c: any) => {
                        if (c.key !== childKey) return c;
                        const perms = c.permissions || {};
                        return { ...c, permissions: { ...perms, [perm]: !perms[perm] } };
                    }),
                };
            })
        );
    };

    const handleAddCustomMenu = (e: React.FormEvent) => {
        e.preventDefault();
        if (!newItem.key.trim() || !newItem.label.trim()) return;
        const cleanKey = newItem.key.trim().replace(/^\/+/, '');
        setEditableMenus((prev) =>
            prev.map((group) => {
                if (group.key !== newItem.groupKey) return group;
                return {
                    ...group,
                    children: [
                        ...(group.children || []),
                        {
                            key: cleanKey,
                            label: newItem.label.trim(),
                            icon: newItem.icon,
                            roles: [selectedRole],
                            permissions: {
                                create: true,
                                read: true,
                                update: true,
                                delete: false,
                            },
                        },
                    ],
                };
            })
        );
        setIsAddModalOpen(false);
        setNewItem({ groupKey: editableMenus[0]?.key || 'main', key: '', label: '', icon: 'LayoutGrid' });
    };

    const handleSave = async () => {
        setSaving(true);
        try {
            const res = await roleMenusApi.updateRole(selectedRole, editableMenus);
            if (res?.status) {
                AlertMessages.getSuccessMessage(`Saved dynamic menus for ${selectedRole}`);
                if (user?.role === selectedRole) {
                    updateMenus(editableMenus);
                }
                await fetchAll();
            } else {
                AlertMessages.getErrorMessage(res?.message || 'Failed to save menus');
            }
        } catch (err: any) {
            AlertMessages.getErrorMessage(err?.message || 'Failed to save menus');
        } finally {
            setSaving(false);
        }
    };

    const handleReset = async () => {
        setSaving(true);
        try {
            const res = await roleMenusApi.resetRole(selectedRole);
            if (res?.status) {
                const defaultMenus = res.data?.menus || [];
                setEditableMenus(defaultMenus);
                AlertMessages.getSuccessMessage(`Reset ${selectedRole} menus to default`);
                if (user?.role === selectedRole) {
                    updateMenus(defaultMenus);
                }
                await fetchAll();
            }
        } catch (err: any) {
            AlertMessages.getErrorMessage(err?.message || 'Failed to reset menus');
        } finally {
            setSaving(false);
        }
    };

    return (
        <RouteGuard requiredRoles={[UserRoleEnum.ADMIN, UserRoleEnum.SUPER_ADMIN]}>
            <div className="p-4 sm:p-6 lg:p-8 space-y-6">
                <PageHeader
                    title="Role & Menu Studio"
                    description="Dynamically configure sidebar navigation & CRUD permissions per role"
                    icon={<ShieldCheck className="h-6 w-6 text-indigo-600 dark:text-indigo-400" />}
                    actions={
                        <div className="flex items-center gap-2">
                            <Button
                                variant="outline"
                                onClick={() => {
                                    setNewItem((prev) => ({
                                        ...prev,
                                        groupKey: editableMenus[0]?.key || 'main',
                                    }));
                                    setIsAddModalOpen(true);
                                }}
                                leftIcon={<Plus className="h-4 w-4" />}
                            >
                                Add Custom Link
                            </Button>
                            <Button
                                variant="outline"
                                onClick={handleReset}
                                disabled={saving}
                                leftIcon={<RotateCcw className="h-4 w-4" />}
                            >
                                Reset Default
                            </Button>
                            <Button
                                variant="primary"
                                onClick={handleSave}
                                isLoading={saving}
                                leftIcon={<Save className="h-4 w-4" />}
                            >
                                Save Role Config
                            </Button>
                        </div>
                    }
                />

                {/* Role Pills */}
                <div className="flex flex-wrap gap-2">
                    {rolesData.map((r) => {
                        const active = r.role === selectedRole;
                        return (
                            <button
                                key={r.role}
                                onClick={() => handleSelectRole(r.role)}
                                className={`flex items-center gap-2 px-4 py-2 rounded-xl text-xs font-black uppercase tracking-wider border transition-all ${
                                    active
                                        ? 'bg-indigo-600 text-white border-indigo-600 shadow-lg shadow-indigo-500/20'
                                        : 'bg-white dark:bg-slate-900 text-slate-700 dark:text-slate-300 border-slate-200 dark:border-slate-800 hover:border-indigo-300'
                                }`}
                            >
                                <span>{r.role.replace('_', ' ')}</span>
                                {r.isCustomized && (
                                    <span
                                        className={`px-1.5 py-0.5 rounded text-[9px] ${
                                            active
                                                ? 'bg-white/20 text-white'
                                                : 'bg-amber-100 text-amber-700 dark:bg-amber-900/40 dark:text-amber-300'
                                        }`}
                                    >
                                        Custom
                                    </span>
                                )}
                            </button>
                        );
                    })}
                </div>

                {loading ? (
                    <Card className="p-8 text-center text-sm text-slate-500">
                        Loading role permissions...
                    </Card>
                ) : (
                    <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
                        {/* Available Catalog */}
                        <div className="lg:col-span-4">
                            <Card className="p-5 space-y-4">
                                <div>
                                    <h3 className="text-sm font-black uppercase tracking-tight text-slate-900 dark:text-white">
                                        Module Catalog
                                    </h3>
                                    <p className="text-xs text-slate-500">
                                        Toggle modules included for <strong className="uppercase">{selectedRole}</strong>
                                    </p>
                                </div>

                                <div className="space-y-3">
                                    {catalog.map((group) => {
                                        const enabledGroup = editableMenus.find((g) => g.key === group.key);
                                        return (
                                            <div
                                                key={group.key}
                                                className="p-3 rounded-xl border border-slate-200 dark:border-slate-800 space-y-2"
                                            >
                                                <button
                                                    type="button"
                                                    onClick={() => toggleCatalogGroup(group)}
                                                    className="w-full flex items-center justify-between text-left"
                                                >
                                                    <span className="text-xs font-black uppercase tracking-wide text-slate-900 dark:text-white">
                                                        {group.label}
                                                    </span>
                                                    {enabledGroup ? (
                                                        <CheckSquare className="h-4 w-4 text-indigo-600" />
                                                    ) : (
                                                        <Square className="h-4 w-4 text-slate-400" />
                                                    )}
                                                </button>

                                                {enabledGroup && (
                                                    <div className="pl-3 border-l border-slate-200 dark:border-slate-700 space-y-1.5">
                                                        {(group.children || []).map((child: any) => {
                                                            const childEnabled = (enabledGroup.children || []).some(
                                                                (c: any) => c.key === child.key
                                                            );
                                                            return (
                                                                <button
                                                                    key={child.key}
                                                                    type="button"
                                                                    onClick={() => toggleChildItem(group.key, child)}
                                                                    className="w-full flex items-center justify-between text-xs text-slate-600 dark:text-slate-300 hover:text-indigo-600 py-0.5"
                                                                >
                                                                    <span>{child.label}</span>
                                                                    {childEnabled ? (
                                                                        <CheckSquare className="h-3.5 w-3.5 text-emerald-500" />
                                                                    ) : (
                                                                        <Square className="h-3.5 w-3.5 text-slate-400" />
                                                                    )}
                                                                </button>
                                                            );
                                                        })}
                                                    </div>
                                                )}
                                            </div>
                                        );
                                    })}
                                </div>
                            </Card>
                        </div>

                        {/* Active Permission Matrix */}
                        <div className="lg:col-span-8">
                            <Card className="p-5 space-y-4">
                                <div className="flex items-center justify-between">
                                    <div>
                                        <h3 className="text-sm font-black uppercase tracking-tight text-slate-900 dark:text-white">
                                            Active Sidebar & Permission Matrix
                                        </h3>
                                        <p className="text-xs text-slate-500">
                                            {currentRoleInfo?.isCustomized
                                                ? `Customized${currentRoleInfo.updatedBy ? ` by ${currentRoleInfo.updatedBy}` : ''}`
                                                : 'Using default role permissions'}
                                        </p>
                                    </div>
                                    <Badge variant={currentRoleInfo?.isCustomized ? 'warning' : 'success'}>
                                        {currentRoleInfo?.isCustomized ? 'Custom Override' : 'Default'}
                                    </Badge>
                                </div>

                                {editableMenus.length === 0 ? (
                                    <div className="p-8 text-center text-xs text-slate-400 border-2 border-dashed border-slate-200 dark:border-slate-800 rounded-2xl">
                                        No menu groups enabled for this role. Enable a group on the left.
                                    </div>
                                ) : (
                                    <div className="space-y-4">
                                        {editableMenus.map((group) => (
                                            <div
                                                key={group.key}
                                                className="rounded-2xl border border-slate-200 dark:border-slate-800 overflow-hidden"
                                            >
                                                <div className="px-4 py-3 bg-slate-50 dark:bg-slate-800/60 flex items-center justify-between">
                                                    <span className="text-xs font-black uppercase tracking-wider text-slate-800 dark:text-white">
                                                        {group.label}
                                                    </span>
                                                    <div className="flex items-center gap-2">
                                                        {PERM_KEYS.map((p) => (
                                                            <button
                                                                key={p}
                                                                type="button"
                                                                onClick={() => togglePermission(group.key, null, p)}
                                                                className={`px-2 py-0.5 rounded text-[10px] font-bold uppercase transition-colors ${
                                                                    group.permissions?.[p]
                                                                        ? 'bg-indigo-600 text-white'
                                                                        : 'bg-slate-200 dark:bg-slate-700 text-slate-500'
                                                                }`}
                                                            >
                                                                {p}
                                                            </button>
                                                        ))}
                                                    </div>
                                                </div>

                                                <div className="divide-y divide-slate-100 dark:divide-slate-800/70">
                                                    {(group.children || []).map((child: any) => (
                                                        <div
                                                            key={child.key}
                                                            className="px-4 py-2.5 flex items-center justify-between gap-4"
                                                        >
                                                            <div className="min-w-0">
                                                                <p className="text-xs font-bold text-slate-800 dark:text-slate-200">
                                                                    {child.label}
                                                                </p>
                                                                <p className="text-[10px] font-mono text-slate-400">
                                                                    /{child.key}
                                                                </p>
                                                            </div>
                                                            <div className="flex items-center gap-2 shrink-0">
                                                                {PERM_KEYS.map((p) => (
                                                                    <button
                                                                        key={p}
                                                                        type="button"
                                                                        onClick={() =>
                                                                            togglePermission(group.key, child.key, p)
                                                                        }
                                                                        className={`px-2 py-0.5 rounded text-[10px] font-bold uppercase transition-colors ${
                                                                            child.permissions?.[p]
                                                                                ? 'bg-emerald-600 text-white'
                                                                                : 'bg-slate-100 dark:bg-slate-800 text-slate-400'
                                                                        }`}
                                                                    >
                                                                        {p}
                                                                    </button>
                                                                ))}
                                                                <button
                                                                    type="button"
                                                                    onClick={() => toggleChildItem(group.key, child)}
                                                                    className="p-1 text-slate-400 hover:text-rose-500"
                                                                    title="Remove item"
                                                                >
                                                                    <Trash2 className="h-3.5 w-3.5" />
                                                                </button>
                                                            </div>
                                                        </div>
                                                    ))}
                                                </div>
                                            </div>
                                        ))}
                                    </div>
                                )}
                            </Card>
                        </div>
                    </div>
                )}

                <Modal
                    isOpen={isAddModalOpen}
                    onClose={() => setIsAddModalOpen(false)}
                    title="Add Custom Menu Link"
                    size="md"
                >
                    <form onSubmit={handleAddCustomMenu} className="p-5 space-y-4">
                        <div>
                            <label className="block text-xs font-bold text-slate-700 dark:text-slate-300 mb-1">
                                Target Group
                            </label>
                            <select
                                value={newItem.groupKey}
                                onChange={(e) => setNewItem({ ...newItem, groupKey: e.target.value })}
                                className="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 text-sm"
                            >
                                {editableMenus.map((g) => (
                                    <option key={g.key} value={g.key}>
                                        {g.label}
                                    </option>
                                ))}
                            </select>
                        </div>
                        <Input
                            label="Menu Label"
                            value={newItem.label}
                            onChange={(e) => setNewItem({ ...newItem, label: e.target.value })}
                            placeholder="e.g. Custom Fields"
                            required
                        />
                        <Input
                            label="Route Path (without leading /)"
                            value={newItem.key}
                            onChange={(e) => setNewItem({ ...newItem, key: e.target.value })}
                            placeholder="e.g. custom-fields"
                            required
                        />
                        <div className="flex justify-end gap-2 pt-3 border-t border-slate-100 dark:border-slate-800">
                            <Button type="button" variant="outline" onClick={() => setIsAddModalOpen(false)}>
                                Cancel
                            </Button>
                            <Button type="submit" variant="primary">
                                Add Link
                            </Button>
                        </div>
                    </form>
                </Modal>
            </div>
        </RouteGuard>
    );
}
