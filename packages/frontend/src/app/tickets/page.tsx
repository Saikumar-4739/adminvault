'use client';

import React, { Suspense } from 'react';
import { useSearchParams } from 'next/navigation';
import { RouteGuard } from '@/components/auth/RouteGuard';
import { JiraBoardWorkspace } from '@/components/tickets/JiraBoardWorkspace';

function TicketsPageInner() {
    const searchParams = useSearchParams();
    const rawId = searchParams.get('ticketId');
    const initialTicketId = rawId && !Number.isNaN(Number(rawId)) ? Number(rawId) : null;

    return (
        <RouteGuard requiredMenu="tickets">
            <div className="p-4 sm:p-6">
                <JiraBoardWorkspace
                    title="Service Board (Jira)"
                    description="Kanban workflow board, backlog triage, SLA tracking, time logs & AI auto-triage"
                    defaultView="board"
                    initialTicketId={initialTicketId}
                />
            </div>
        </RouteGuard>
    );
}

export default function TicketsPage() {
    return (
        <Suspense fallback={<div className="p-8 text-center text-sm text-slate-500">Loading Service Board...</div>}>
            <TicketsPageInner />
        </Suspense>
    );
}
