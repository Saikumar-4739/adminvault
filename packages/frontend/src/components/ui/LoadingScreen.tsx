'use client';

import React from 'react';

/**
 * Global Loading Component for Admin Vault
 * Provides a smooth transition between pages and consistent visual feedback
 */
interface LoadingScreenProps {
    message?: string;
}

export const LoadingScreen: React.FC<LoadingScreenProps> = ({ message }) => {
    return (
        <div className="fixed inset-0 z-[9999] flex items-center justify-center bg-slate-50/95 dark:bg-slate-950/90 backdrop-blur-xl transition-all duration-500">
            <div className="relative flex flex-col items-center">
                {/* Visual Glow Effect */}
                <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-56 h-56 bg-indigo-500/10 dark:bg-blue-600/20 blur-[90px] rounded-full animate-pulse" />

                {/* Logo Section */}
                <div className="relative flex flex-col items-center gap-3">
                    <div className="p-3 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200/80 dark:border-slate-800 shadow-lg shadow-indigo-500/10">
                        <img
                            src="/admin-vault-logo.svg"
                            alt="Admin Vault"
                            className="h-12 w-12 object-contain"
                        />
                    </div>
                    <div className="flex flex-col items-center">
                        <h1 className="text-xl font-black tracking-tight text-slate-900 dark:text-white leading-none">
                            Admin Vault
                        </h1>
                        {message && (
                            <p className="text-xs font-medium text-slate-500 dark:text-slate-400 mt-2">
                                {message}
                            </p>
                        )}
                        <div className="h-1.5 w-36 bg-slate-200 dark:bg-slate-800 mt-4 rounded-full overflow-hidden">
                            <div className="h-full bg-gradient-to-r from-indigo-600 to-blue-500 w-1/2 rounded-full animate-[loading-bar_1.4s_infinite_ease-in-out]" />
                        </div>
                    </div>
                </div>
            </div>

            <style jsx>{`
                @keyframes loading-bar {
                    0% { transform: translateX(-120%); }
                    100% { transform: translateX(220%); }
                }
            `}</style>
        </div>
    );
};
