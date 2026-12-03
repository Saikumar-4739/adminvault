'use client';

import { useEffect } from 'react';
import { useRouter, useSearchParams } from 'next/navigation';
import { useAuth } from '@/contexts/AuthContext';
import { AlertMessages } from '@/lib/utils/AlertMessages';

export default function AuthCallbackPage() {
    const router = useRouter();
    const searchParams = useSearchParams();
    const { loginWithTokens } = useAuth();

    useEffect(() => {
        const accessToken = searchParams.get('accessToken');
        const refreshToken = searchParams.get('refreshToken');
        const error = searchParams.get('error');

        if (error) {
            AlertMessages.getErrorMessage('Authentication failed');
            router.push('/login');
            return;
        }

        if (accessToken && refreshToken) {
            // Store tokens in AuthContext/LocalStorage
            loginWithTokens(accessToken, refreshToken).then(() => {
                AlertMessages.getSuccessMessage('Logged in with Google successfully!');
                router.push('/welcome');
            }).catch(() => {
                AlertMessages.getErrorMessage('Failed to complete Google authentication');
                router.push('/login');
            });
        } else {
            router.push('/login');
        }
    }, [router, searchParams, loginWithTokens]);

    return (
        <div className="min-h-screen flex items-center justify-center bg-slate-50 dark:bg-slate-950">
            <div className="flex flex-col items-center gap-4">
                <div className="animate-spin rounded-full h-12 w-12 border-4 border-indigo-600 dark:border-blue-500 border-t-transparent shadow-lg shadow-indigo-500/20"></div>
                <p className="text-slate-700 dark:text-white font-medium animate-pulse">Completing authentication...</p>
            </div>
        </div>
    );
}
