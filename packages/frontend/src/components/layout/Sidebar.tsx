'use client';

import { usePathname, useSearchParams } from 'next/navigation';
import Link from 'next/link';
import { useState, useEffect, useMemo, useRef } from 'react';
import { useAuth } from '@/contexts/AuthContext';
import {
    Package, LayoutDashboard, ChevronLeft, ChevronRight, Settings2,
    FileText, BarChart3, Mail, Users, Laptop, ShoppingCart, Key, Network,
    ShieldCheck, Ticket, PlusCircle, UserCircle, BookOpen, CheckSquare,
    Library, Globe, HelpCircle, LayoutGrid, Slack, Contact, Monitor,
    History, ClipboardCheck, Store, ShieldAlert, Shield, Lock, UserCheck,
    SlidersHorizontal, Activity, Sparkles, Leaf, ChevronsUpDown, ChevronsDownUp
} from 'lucide-react';

const IconMap: Record<string, any> = {
    LayoutDashboard,
    Settings2,
    BarChart3,
    FileText,
    Mail,
    Users,
    Laptop,
    ShoppingCart,
    Key,
    Network,
    ShieldCheck,
    Ticket,
    PlusCircle,
    UserCircle,
    BookOpen,
    CheckSquare,
    Library,
    Globe,
    HelpCircle,
    LayoutGrid,
    Package,
    Slack,
    Contact,
    Monitor,
    History,
    ClipboardCheck,
    Store,
    ShieldAlert,
    Shield,
    Lock,
    UserCheck,
    SlidersHorizontal,
    Activity,
    Sparkles,
    Leaf
};

const getIcon = (name: string) => IconMap[name] || Package;

interface SidebarProps {
    isOpen?: boolean;
    isDesktopExpanded?: boolean;
    onToggleDesktop?: () => void;
    onExpandDesktop?: () => void;
    onClose?: () => void;
}

export const Sidebar: React.FC<SidebarProps> = ({
    isOpen = false,
    isDesktopExpanded = true,
    onToggleDesktop,
    onExpandDesktop,
    onClose,
}) => {
    const pathname = usePathname();
    const searchParams = useSearchParams();
    const { user, allowedMenus } = useAuth();
    const [expandedGroups, setExpandedGroups] = useState<string[]>([]);
    const hasInitializedGroupsRef = useRef(false);

    // Close mobile menu on route change
    useEffect(() => {
        if (onClose) onClose();
    }, [pathname, onClose]);

    // Build hierarchy for sidebar categories
    // The backend now sends a nested structure with 'children'
    const menuTree = useMemo(() => {
        return allowedMenus || [];
    }, [allowedMenus]);

    const collapsibleGroupKeys = useMemo(
        () => menuTree.filter((m: any) => m.children?.length > 0).map((m: any) => m.key),
        [menuTree]
    );

    // Open all menu groups initially once menuTree loads
    useEffect(() => {
        if (!hasInitializedGroupsRef.current && collapsibleGroupKeys.length > 0) {
            hasInitializedGroupsRef.current = true;
            setExpandedGroups(collapsibleGroupKeys);
        }
    }, [collapsibleGroupKeys]);

    const areAllExpanded =
        collapsibleGroupKeys.length > 0 &&
        collapsibleGroupKeys.every((key: string) => expandedGroups.includes(key));

    const toggleGroup = (key: string) => {
        setExpandedGroups(prev =>
            prev.includes(key)
                ? prev.filter(k => k !== key)
                : [...prev, key]
        );
    };

    const toggleAllGroups = () => {
        setExpandedGroups(areAllExpanded ? [] : collapsibleGroupKeys);
    };

    const showLabels = isOpen || isDesktopExpanded;

    const renderMenuItem = (item: any, depth = 0) => {
        const children = item.children || [];
        const hasChildren = children.length > 0;
        const isExpanded = expandedGroups.includes(item.key);
        const Icon = getIcon(item.icon);

        // Handle active state for links with query parameters (e.g., masters?view=credential-vault)
        const [keyPath, keyQuery] = item.key.split('?');
        const isActive = keyQuery
            ? pathname === `/${keyPath}` && searchParams.toString().includes(keyQuery)
            : pathname?.startsWith(`/${item.key}`);

        if (!showLabels && depth === 0) {
            return (
                <div key={item.key} className="w-full px-2 mb-1">
                    {hasChildren ? (
                        <button
                            type="button"
                            title={item.label}
                            onClick={() => {
                                onExpandDesktop?.();
                                setExpandedGroups(prev => (prev.includes(item.key) ? prev : [...prev, item.key]));
                            }}
                            className={`w-11 h-11 mx-auto flex items-center justify-center rounded-xl transition-all ${
                                isExpanded
                                    ? 'bg-slate-900 text-blue-400'
                                    : 'text-slate-400 hover:bg-slate-900 hover:text-white'
                            }`}
                        >
                            <Icon strokeWidth={2.25} className="h-5 w-5" />
                        </button>
                    ) : (
                        <Link
                            href={`/${item.key}`}
                            title={item.label}
                            className={`w-11 h-11 mx-auto flex items-center justify-center rounded-xl transition-all ${
                                isActive
                                    ? 'bg-blue-900/30 text-blue-400'
                                    : 'text-slate-400 hover:bg-slate-900 hover:text-white'
                            }`}
                        >
                            <Icon strokeWidth={2.25} className="h-5 w-5" />
                        </Link>
                    )}
                </div>
            );
        }

        return (
            <div key={item.key} className="w-full">
                <div className="px-3 mb-0.5">
                    <div
                        onClick={() => hasChildren ? toggleGroup(item.key) : null}
                        className={`w-full`}
                    >
                        {hasChildren ? (
                            <button
                                className={`w-full flex items-center justify-between px-3 py-2 rounded-lg transition-all group ${isExpanded
                                    ? 'text-white bg-slate-900/50'
                                    : 'text-slate-400 hover:bg-slate-900 hover:text-white'
                                    }`}
                            >
                                <div className="flex items-center gap-3">
                                    <Icon strokeWidth={2.5} className={`h-4 w-4 shrink-0 ${isExpanded ? 'text-blue-600' : 'text-slate-400 group-hover:text-slate-600'}`} />
                                    <span className="text-sm font-semibold tracking-tight truncate">{item.label}</span>
                                </div>
                                <ChevronRight className={`h-4 w-4 transition-transform duration-200 ${isExpanded ? 'rotate-90' : ''} text-slate-400`} />
                            </button>
                        ) : (
                            <Link
                                href={`/${item.key}`}
                                className={`flex items-center gap-3 px-3 py-2 rounded-lg transition-all group ${isActive
                                    ? 'bg-blue-900/20 text-blue-400'
                                    : 'text-slate-400 hover:bg-slate-900 hover:text-white'
                                    }`}
                            >
                                <Icon strokeWidth={2.5} className={`h-4 w-4 shrink-0 ${isActive ? 'text-blue-400' : 'text-slate-400 group-hover:text-slate-600'}`} />
                                <span className="text-sm font-semibold tracking-tight truncate">{item.label}</span>
                            </Link>
                        )}
                    </div>
                </div>

                {hasChildren && isExpanded && (
                    <div className="ml-4 pl-4 border-l border-slate-800 mt-0.5 space-y-0.5 pr-3">
                        {children.map((child: any) => renderMenuItem(child, depth + 1))}
                    </div>
                )}
            </div>
        );
    };

    if (!user) return null;

    return (
        <aside className={`
            fixed lg:static inset-y-0 left-0 z-[60]
            h-screen flex flex-col transition-all duration-300 ease-in-out 
            border-r border-slate-800 bg-slate-950
            ${isOpen ? 'translate-x-0 shadow-2xl w-72' : `-translate-x-full lg:translate-x-0 ${isDesktopExpanded ? 'lg:w-72' : 'lg:w-[72px]'}`}
        `}>
            <div className={`h-16 flex items-center ${showLabels ? 'px-5' : 'px-2 justify-center'} border-b border-slate-900`}>
                <div className={`flex items-center ${showLabels ? 'gap-3 w-full' : 'justify-center'} `}>
                    <Link href="/welcome" className={`flex items-center gap-3 group ${showLabels ? 'flex-1 justify-start' : 'justify-center'}`}>
                        <div className="w-8 h-8 flex items-center justify-center text-white shrink-0 overflow-hidden group-hover:scale-110 transition-transform">
                            <img src="/admin-vault-logo.svg" alt="Logo" className="h-8 w-8 object-contain" />
                        </div>
                        {showLabels && (
                            <h1 className="text-lg font-black text-white tracking-tight group-hover:text-blue-400 transition-colors whitespace-nowrap">
                                Admin Vault
                            </h1>
                        )}
                    </Link>
                    {showLabels && onToggleDesktop && (
                        <button
                            type="button"
                            onClick={onToggleDesktop}
                            title="Collapse sidebar"
                            className="hidden lg:inline-flex p-1.5 rounded-md hover:bg-slate-800 text-slate-400 hover:text-white"
                        >
                            <ChevronLeft className="h-4 w-4" />
                        </button>
                    )}
                    <button onClick={onClose} className="lg:hidden p-1 rounded-md hover:bg-slate-800 text-slate-400">
                        <ChevronLeft className="h-5 w-5" />
                    </button>
                </div>
            </div>

            <div className="flex-1 overflow-y-auto overflow-x-hidden scrollbar-hide py-4 space-y-1">
                {showLabels && collapsibleGroupKeys.length > 0 && (
                    <div className="px-4 pb-2 mb-1 flex items-center justify-between border-b border-slate-900">
                        <span className="text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                            Navigation
                        </span>
                        <button
                            type="button"
                            onClick={toggleAllGroups}
                            className="inline-flex items-center gap-1 px-2 py-1 rounded-md text-[11px] font-semibold text-slate-300 hover:text-white bg-slate-900 hover:bg-slate-800 border border-slate-800 transition-colors"
                        >
                            {areAllExpanded ? (
                                <>
                                    <ChevronsDownUp className="h-3 w-3" />
                                    Collapse All
                                </>
                            ) : (
                                <>
                                    <ChevronsUpDown className="h-3 w-3" />
                                    Open All
                                </>
                            )}
                        </button>
                    </div>
                )}
                {menuTree.map((item) => renderMenuItem(item))}
            </div>

            {!showLabels && onToggleDesktop && (
                <div className="hidden lg:flex items-center justify-center py-3 border-t border-slate-900">
                    <button
                        type="button"
                        onClick={onToggleDesktop}
                        title="Expand sidebar"
                        className="w-10 h-10 flex items-center justify-center rounded-xl text-slate-400 hover:bg-slate-900 hover:text-white transition-colors"
                    >
                        <ChevronRight className="h-4 w-4" />
                    </button>
                </div>
            )}
        </aside>
    );
};
