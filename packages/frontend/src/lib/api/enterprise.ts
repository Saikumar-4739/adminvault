import apiClient from '@/lib/api-client';

export const iamApi = {
    async setUserStatus(userId: number, status: boolean) {
        const { data } = await apiClient.post(`/iam/users/${userId}/status`, { status });
        return data;
    },
    async forceLogout(userId: number) {
        const { data } = await apiClient.post(`/iam/users/${userId}/force-logout`);
        return data;
    },
    async listSessions() {
        const { data } = await apiClient.get('/iam/sessions');
        return data;
    },
    async revokeSession(tokenId: number) {
        const { data } = await apiClient.delete(`/iam/sessions/${tokenId}`);
        return data;
    },
    async mfaStatus() {
        const { data } = await apiClient.get('/iam/mfa/status');
        return data;
    },
    async setupMfa() {
        const { data } = await apiClient.post('/iam/mfa/setup');
        return data;
    },
    async verifyMfa(code: string) {
        const { data } = await apiClient.post('/iam/mfa/verify', { code });
        return data;
    },
    async disableMfa() {
        const { data } = await apiClient.post('/iam/mfa/disable');
        return data;
    },
};

export const tenantsApi = {
    async getSettings(companyId?: number) {
        const { data } = await apiClient.get('/tenants/settings', {
            params: companyId ? { companyId } : undefined,
        });
        return data;
    },
    async updateSettings(payload: Record<string, any>) {
        const { data } = await apiClient.put('/tenants/settings', payload);
        return data;
    },
    async overview() {
        const { data } = await apiClient.get('/tenants/overview');
        return data;
    },
    async complianceReport(companyId?: number) {
        const { data } = await apiClient.get('/tenants/compliance-report', {
            params: companyId ? { companyId } : undefined,
        });
        return data;
    },
};

export const integrationsApi = {
    async listApiKeys() {
        const { data } = await apiClient.get('/integrations/api-keys');
        return data;
    },
    async createApiKey(payload: { name: string; scopes: string[]; expiresInDays?: number }) {
        const { data } = await apiClient.post('/integrations/api-keys', payload);
        return data;
    },
    async deleteApiKey(id: number) {
        const { data } = await apiClient.delete(`/integrations/api-keys/${id}`);
        return data;
    },
    async listWebhooks() {
        const { data } = await apiClient.get('/integrations/webhooks');
        return data;
    },
    async createWebhook(payload: { name: string; url: string; events: string[] }) {
        const { data } = await apiClient.post('/integrations/webhooks', payload);
        return data;
    },
    async testWebhook(id: number) {
        const { data } = await apiClient.post(`/integrations/webhooks/${id}/test`);
        return data;
    },
    async deleteWebhook(id: number) {
        const { data } = await apiClient.delete(`/integrations/webhooks/${id}`);
        return data;
    },
};

export const workflowsApi = {
    async listRecipes() {
        const { data } = await apiClient.get('/workflows/recipes');
        return data;
    },
    async createRecipe(payload: {
        name: string;
        triggerEvent: string;
        actionType: string;
    }) {
        const { data } = await apiClient.post('/workflows/recipes', payload);
        return data;
    },
    async triggerRecipe(id: number) {
        const { data } = await apiClient.post(`/workflows/recipes/${id}/trigger`);
        return data;
    },
    async deleteRecipe(id: number) {
        const { data } = await apiClient.delete(`/workflows/recipes/${id}`);
        return data;
    },
    async listChecklists() {
        const { data } = await apiClient.get('/workflows/checklists');
        return data;
    },
    async createChecklist(payload: {
        employeeName: string;
        employeeEmail: string;
        checklistType: 'onboarding' | 'offboarding';
    }) {
        const { data } = await apiClient.post('/workflows/checklists', payload);
        return data;
    },
    async updateChecklist(id: number, tasks: any[]) {
        const { data } = await apiClient.put(`/workflows/checklists/${id}`, { tasks });
        return data;
    },
    async listJit() {
        const { data } = await apiClient.get('/workflows/jit');
        return data;
    },
    async createJit(payload: {
        requestedRole: string;
        reason: string;
        durationMinutes: number;
    }) {
        const { data } = await apiClient.post('/workflows/jit', payload);
        return data;
    },
    async approveJit(id: number) {
        const { data } = await apiClient.post(`/workflows/jit/${id}/approve`);
        return data;
    },
    async revokeJit(id: number) {
        const { data } = await apiClient.post(`/workflows/jit/${id}/revoke`);
        return data;
    },
};

export const intelligenceApi = {
    async nlSearch(query: string) {
        const { data } = await apiClient.post('/intelligence/nl-search', { query });
        return data;
    },
    async triageTicket(subject: string, description: string) {
        const { data } = await apiClient.post('/intelligence/triage-ticket', {
            subject,
            description,
        });
        return data;
    },
    async listSaas() {
        const { data } = await apiClient.get('/intelligence/saas');
        return data;
    },
    async createSaas(payload: Record<string, any>) {
        const { data } = await apiClient.post('/intelligence/saas', payload);
        return data;
    },
    async deleteSaas(id: number) {
        const { data } = await apiClient.delete(`/intelligence/saas/${id}`);
        return data;
    },
    async listEsg() {
        const { data } = await apiClient.get('/intelligence/esg');
        return data;
    },
    async createEsg(payload: Record<string, any>) {
        const { data } = await apiClient.post('/intelligence/esg', payload);
        return data;
    },
    async deleteEsg(id: number) {
        const { data } = await apiClient.delete(`/intelligence/esg/${id}`);
        return data;
    },
};
