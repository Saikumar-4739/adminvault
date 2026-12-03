'use client';

import React from 'react';
import { RouteGuard } from '@/components/auth/RouteGuard';
import { JiraBoardWorkspace } from '@/components/tickets/JiraBoardWorkspace';

export default function CreateTicketPage() {
    return (
        <RouteGuard requiredMenu="create-ticket">
            <div className="p-4 sm:p-6">
                <JiraBoardWorkspace
                    title="Service Desk Portal"
                    description="Submit IT incidents, service requests, bugs & changes and track progress live"
                    defaultMineOnly={true}
                    defaultView="list"
                />
            </div>
        </RouteGuard>
    );
}
