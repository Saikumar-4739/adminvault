'use client';

import React, { useMemo } from 'react';
import Link from 'next/link';
import {
    Activity,
    ArrowRight,
    BookOpen,
    Contact,
    Key,
    Monitor,
    PlusCircle,
    Settings2,
    ShieldCheck,
    SlidersHorizontal,
    Ticket,
    UserCheck,
} from 'lucide-react';
import { useAuth } from '@/contexts/AuthContext';

interface QuickLink {
    key: string;
    title: string;
    href: string;
    icon: React.ElementType;
}

const QUICK_LINKS: QuickLink[] = [
    { key: 'assets', title: 'Hardware Assets', href: '/assets', icon: Monitor },
    { key: 'licenses', title: 'Software Licenses', href: '/licenses', icon: Key },
    { key: 'employees', title: 'Employees', href: '/employees', icon: Contact },
    { key: 'tickets', title: 'Support Tickets', href: '/tickets', icon: Ticket },
    { key: 'create-ticket', title: 'Create Ticket', href: '/create-ticket', icon: PlusCircle },
    { key: 'custom-fields', title: 'Custom Fields', href: '/custom-fields', icon: SlidersHorizontal },
    { key: 'role-permissions', title: 'Role & Menu Studio', href: '/role-permissions', icon: ShieldCheck },
    { key: 'activity-logs', title: 'Activity Logs', href: '/activity-logs', icon: Activity },
    { key: 'users-management', title: 'Users & Access', href: '/users-management', icon: UserCheck },
    { key: 'masters', title: 'Masters', href: '/masters', icon: Settings2 },
    { key: 'knowledge-base', title: 'Help Center', href: '/knowledge-base', icon: BookOpen },
];

function collectAllowedKeys(menus: any[]): Set<string> {
    const keys = new Set<string>();
    for (const item of menus || []) {
        if (item?.key && item?.permissions?.read !== false) keys.add(item.key);
        if (Array.isArray(item?.children)) {
            for (const child of item.children) {
                if (child?.key && child?.permissions?.read !== false) keys.add(child.key);
            }
        }
    }
    return keys;
}

const WelcomePage: React.FC = () => {
    const { user, allowedMenus } = useAuth();

    const visibleLinks = useMemo(() => {
        const allowedKeys = collectAllowedKeys(allowedMenus);
        if (allowedKeys.size === 0) {
            return QUICK_LINKS.filter((item) =>
                ['create-ticket', 'knowledge-base'].includes(item.key)
            ).slice(0, 6);
        }
        return QUICK_LINKS.filter((item) => allowedKeys.has(item.key)).slice(0, 6);
    }, [allowedMenus]);

    return (
        <div className="min-h-[80vh] flex items-center justify-center p-6 bg-slate-50 dark:bg-slate-950">
            <div className="w-full max-w-3xl space-y-6">
                <div className="text-center space-y-2">
                    <h1 className="text-2xl sm:text-3xl font-black tracking-tight text-slate-900 dark:text-white">
                        Welcome to{' '}
                        <span className="text-indigo-600 dark:text-indigo-400">Admin Vault</span>
                        {user?.fullName ? `, ${user.fullName}` : ''}
                    </h1>
                    <p className="text-sm text-slate-500 dark:text-slate-400">
                        Manage hardware, software, employees, and support from one workspace.
                    </p>
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-3">
                    {visibleLinks.map((item) => {
                        const Icon = item.icon;
                        return (
                            <Link
                                key={item.key}
                                href={item.href}
                                className="group flex items-center justify-between p-4 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 hover:border-indigo-400 dark:hover:border-indigo-500 hover:shadow-sm transition-all"
                            >
                                <div className="flex items-center gap-3 min-w-0">
                                    <div className="p-2 rounded-lg bg-indigo-50 dark:bg-indigo-950/60 text-indigo-600 dark:text-indigo-400 shrink-0">
                                        <Icon className="h-4 w-4" />
                                    </div>
                                    <span className="text-sm font-semibold text-slate-800 dark:text-slate-200 truncate">
                                        {item.title}
                                    </span>
                                </div>
                                <ArrowRight className="h-4 w-4 text-slate-400 group-hover:text-indigo-500 group-hover:translate-x-0.5 transition-all shrink-0" />
                            </Link>
                        );
                    })}
                </div>
            </div>
        </div>
    );
};

export default WelcomePage;
