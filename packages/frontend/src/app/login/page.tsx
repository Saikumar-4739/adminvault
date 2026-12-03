'use client';

import React, { useState, useCallback, useEffect } from 'react';
import { useRouter } from 'next/navigation';
import { useAuth } from '@/contexts/AuthContext';
import { Lock, Mail, Eye, EyeOff, ArrowRight, Users, Package, Ticket, ShieldCheck, KeyRound, Loader2 } from 'lucide-react';
import { AlertMessages } from '@/lib/utils/AlertMessages';
import { LoginUserModel } from '@bosvault/shared-models';
import Link from 'next/link';
import { configVariables } from '@bosvault/shared-services';
import { hashPassword } from '@/lib/utils';

const LoginPage: React.FC = () => {
    const router = useRouter();
    const { login, isLoading, isAuthenticated } = useAuth();
    const [formData, setFormData] = useState({ email: '', password: '' });
    const [showPassword, setShowPassword] = useState(false);
    const [isGoogleLoading, setIsGoogleLoading] = useState(false);

    useEffect(() => {
        if (isAuthenticated) {
            router.push('/welcome');
        }
        // Load saved email on mount
        const savedEmail = localStorage.getItem('last_login_email');
        if (savedEmail) {
            setFormData(prev => ({ ...prev, email: savedEmail }));
        }
    }, [isAuthenticated, router]);

    const handleGoogleLogin = useCallback(() => {
        setIsGoogleLoading(true);
        const baseUrl = configVariables.APP_AVS_SERVICE_URL || 'http://localhost:3001';
        window.location.href = `${baseUrl}/auth-users/google`;
    }, []);

    const handleSubmit = useCallback(async (e: React.FormEvent) => {
        e.preventDefault();
        try {
            // Hash the password on frontend before sending to backend to satisfy "payload showing like this i wnat password showi hash"
            const hashedPassword = await hashPassword(formData.password);
            const req = new LoginUserModel(formData.email, hashedPassword);
            const user = await login(req);
            if (user) {
                // Save email for next time
                localStorage.setItem('last_login_email', formData.email);
                AlertMessages.getSuccessMessage('Logged in successfully!');
                router.push('/welcome');
            } else {
                AlertMessages.getErrorMessage('Login Failed: Unable to retrieve user details.');
            }
        } catch (error: any) {
            AlertMessages.getErrorMessage(error?.message || 'Invalid credentials');
        }
    }, [login, formData, router]);

    const handleInputChange = useCallback((e: React.ChangeEvent<HTMLInputElement>) => {
        const { name, value } = e.target;
        setFormData(prev => ({
            ...prev,
            [name]: value,
        }));
    }, []);

    const features = [
        { icon: Users, title: 'Employees', text: 'One directory for every person' },
        { icon: Package, title: 'Assets', text: 'Track hardware & licenses' },
        { icon: Ticket, title: 'Tickets', text: 'Resolve requests faster' },
        { icon: KeyRound, title: 'Credentials', text: 'Encrypted team vault' },
    ];

    const inputClass =
        'w-full h-12 rounded-xl bg-white/[0.04] border border-white/10 pl-11 pr-11 text-sm text-white placeholder:text-slate-500 outline-none transition focus:border-indigo-400/70 focus:bg-white/[0.07] focus:ring-4 focus:ring-indigo-500/15';

    return (
        <div className="relative min-h-screen overflow-hidden bg-[#070B1A] text-white">
            {/* Background */}
            <div className="pointer-events-none absolute inset-0">
                <div className="absolute -top-40 -left-32 h-[560px] w-[560px] rounded-full bg-indigo-600/25 blur-[140px]" />
                <div className="absolute -bottom-48 -right-24 h-[560px] w-[560px] rounded-full bg-sky-500/20 blur-[140px]" />
                <div className="absolute inset-0 bg-[linear-gradient(to_right,#ffffff06_1px,transparent_1px),linear-gradient(to_bottom,#ffffff06_1px,transparent_1px)] bg-[size:40px_40px] [mask-image:radial-gradient(ellipse_70%_60%_at_50%_40%,#000_40%,transparent_100%)]" />
            </div>

            <div className="relative z-10 mx-auto grid min-h-screen w-full max-w-6xl items-center gap-12 px-6 py-10 lg:grid-cols-[1.1fr_440px]">
                {/* Brand panel */}
                <section className="hidden lg:block">
                    <div className="flex items-center gap-3">
                        <img src="/admin-vault-logo.svg" alt="Admin Vault" className="h-12 w-12 drop-shadow-[0_8px_24px_rgba(99,102,241,0.5)]" />
                        <span className="text-xl font-bold tracking-tight">Admin Vault</span>
                    </div>

                    <h1 className="mt-10 text-5xl font-black leading-[1.08] tracking-tight">
                        Run your whole <br />
                        <span className="bg-gradient-to-r from-sky-400 via-indigo-400 to-violet-400 bg-clip-text text-transparent">
                            IT operation
                        </span>{' '}
                        from one vault.
                    </h1>
                    <p className="mt-5 max-w-md text-base leading-relaxed text-slate-400">
                        Employees, assets, licenses, tickets and credentials, secured and organised in a single workspace.
                    </p>

                    <div className="mt-10 grid max-w-xl grid-cols-2 gap-3">
                        {features.map(({ icon: Icon, title, text }) => (
                            <div key={title} className="flex items-start gap-3 rounded-2xl border border-white/10 bg-white/[0.03] p-4 backdrop-blur transition hover:border-indigo-400/40 hover:bg-white/[0.06]">
                                <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-gradient-to-br from-sky-500/25 to-violet-500/25 text-indigo-300">
                                    <Icon className="h-5 w-5" />
                                </span>
                                <div>
                                    <p className="text-sm font-semibold">{title}</p>
                                    <p className="mt-0.5 text-xs text-slate-400">{text}</p>
                                </div>
                            </div>
                        ))}
                    </div>

                    <p className="mt-10 flex items-center gap-2 text-xs text-slate-500">
                        <ShieldCheck className="h-4 w-4 text-emerald-400" /> Passwords are hashed before they leave your browser.
                    </p>
                </section>

                {/* Login card */}
                <section className="w-full">
                    <div className="mb-6 flex items-center justify-center gap-3 lg:hidden">
                        <img src="/admin-vault-logo.svg" alt="Admin Vault" className="h-10 w-10" />
                        <span className="text-lg font-bold">Admin Vault</span>
                    </div>

                    <div className="rounded-3xl border border-white/10 bg-white/[0.05] p-8 shadow-[0_30px_80px_-20px_rgba(0,0,0,0.7)] backdrop-blur-2xl">
                        <h2 className="text-2xl font-bold tracking-tight">Welcome back</h2>
                        <p className="mt-1 text-sm text-slate-400">Sign in to continue to your workspace.</p>

                        <form onSubmit={handleSubmit} className="mt-7 space-y-5">
                            <div className="space-y-2">
                                <label htmlFor="email" className="text-xs font-semibold uppercase tracking-wider text-slate-400">Email</label>
                                <div className="relative">
                                    <Mail className="pointer-events-none absolute left-4 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-500" />
                                    <input id="email" name="email" type="email" required autoComplete="email" placeholder="you@company.com"
                                        value={formData.email} onChange={handleInputChange} className={inputClass} />
                                </div>
                            </div>

                            <div className="space-y-2">
                                <div className="flex items-center justify-between">
                                    <label htmlFor="password" className="text-xs font-semibold uppercase tracking-wider text-slate-400">Password</label>
                                    <Link href="/forgot-password" className="text-xs font-medium text-indigo-400 transition hover:text-indigo-300">Forgot password?</Link>
                                </div>
                                <div className="relative">
                                    <Lock className="pointer-events-none absolute left-4 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-500" />
                                    <input id="password" name="password" type={showPassword ? 'text' : 'password'} required autoComplete="current-password" placeholder="••••••••"
                                        value={formData.password} onChange={handleInputChange} className={inputClass} />
                                    <button type="button" onClick={() => setShowPassword(v => !v)} aria-label={showPassword ? 'Hide password' : 'Show password'}
                                        className="absolute right-3 top-1/2 -translate-y-1/2 rounded-md p-1 text-slate-500 transition hover:text-slate-200">
                                        {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                                    </button>
                                </div>
                            </div>

                            <button type="submit" disabled={isLoading}
                                className="group flex h-12 w-full items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-sky-500 via-indigo-500 to-violet-500 text-sm font-semibold text-white shadow-lg shadow-indigo-500/30 transition hover:brightness-110 active:scale-[0.99] disabled:cursor-not-allowed disabled:opacity-60">
                                {isLoading ? <Loader2 className="h-4 w-4 animate-spin" /> : <>Sign in <ArrowRight className="h-4 w-4 transition group-hover:translate-x-0.5" /></>}
                            </button>
                        </form>

                        <div className="my-6 flex items-center gap-3 text-xs text-slate-500">
                            <span className="h-px flex-1 bg-white/10" /> or <span className="h-px flex-1 bg-white/10" />
                        </div>

                        <button type="button" onClick={handleGoogleLogin} disabled={isGoogleLoading}
                            className="flex h-12 w-full items-center justify-center gap-3 rounded-xl border border-white/10 bg-white/[0.04] text-sm font-medium transition hover:bg-white/[0.09] disabled:opacity-60">
                            {isGoogleLoading ? <Loader2 className="h-4 w-4 animate-spin" /> : (
                                <svg className="h-4 w-4" viewBox="0 0 24 24" aria-hidden="true">
                                    <path fill="#4285F4" d="M23.5 12.3c0-.8-.1-1.6-.2-2.3H12v4.5h6.5a5.6 5.6 0 0 1-2.4 3.7v3h3.9c2.3-2.1 3.5-5.2 3.5-8.9Z" />
                                    <path fill="#34A853" d="M12 24c3.2 0 6-1.1 7.9-2.9l-3.9-3c-1.1.7-2.5 1.2-4 1.2-3.100 0-5.700-2.100-6.600-4.900H1.400v3.100A12 12 0 0 0 12 24Z" />
                                    <path fill="#FBBC05" d="M5.400 14.400a7.200 7.200 0 0 1 0-4.800V6.500H1.400a12 12 0 0 0 0 11l4-3.100Z" />
                                    <path fill="#EA4335" d="M12 4.800c1.800 0 3.300.6 4.600 1.800l3.400-3.400A12 12 0 0 0 1.400 6.500l4 3.100C6.300 6.900 8.900 4.800 12 4.800Z" />
                                </svg>
                            )}
                            Continue with Google
                        </button>

                        <p className="mt-6 text-center text-sm text-slate-400">
                            Need an account?{' '}
                            <Link href="/request-access" className="font-semibold text-indigo-400 transition hover:text-indigo-300">Request access</Link>
                        </p>
                    </div>

                    <p className="mt-6 text-center text-xs text-slate-500">© {new Date().getFullYear()} Admin Vault · Secure Access</p>
                </section>
            </div>
        </div>
    );
};

export default LoginPage;
