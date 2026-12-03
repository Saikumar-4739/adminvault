'use client';

import React, { Suspense } from 'react';
import { useSearchParams } from 'next/navigation';
import { JiraBoardWorkspace } from '@/components/tickets/JiraBoardWorkspace';

function SupportPageInner() {
    const searchParams = useSearchParams();
    const rawId = searchParams.get('ticketId');
    const initialTicketId = rawId && !Number.isNaN(Number(rawId)) ? Number(rawId) : null;

    return (
        <div className="p-4 sm:p-6">
            <JiraBoardWorkspace
                title="Live Issue Collaboration"
                description="Inspect ticket timelines, collaborate via comments, log technician work & manage SLAs"
                defaultView="list"
                initialTicketId={initialTicketId}
            />
        </div>
    );
}

export default function SupportPage() {
    return (
        <Suspense fallback={<div className="p-8 text-center text-sm text-slate-500">Loading Support Workspace...</div>}>
            <SupportPageInner />
        </Suspense>
    );
}
