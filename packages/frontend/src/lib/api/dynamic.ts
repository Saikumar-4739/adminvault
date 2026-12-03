import apiClient from '@/lib/api-client';

export type DynamicEntityType = 'assets' | 'employees' | 'tickets';
export type DynamicFieldType =
    | 'text'
    | 'number'
    | 'select'
    | 'date'
    | 'boolean'
    | 'textarea'
    | 'email'
    | 'url';

export interface CustomFieldDefinition {
    id: number;
    companyId: number;
    entityType: DynamicEntityType;
    fieldKey: string;
    label: string;
    fieldType: DynamicFieldType;
    options: string[];
    placeholder?: string | null;
    defaultValue?: string | null;
    isRequired: boolean;
    isActive: boolean;
    sortOrder: number;
    createdAt?: string;
    updatedAt?: string;
}

export interface RoleMenuConfigItem {
    role: string;
    isCustomized: boolean;
    updatedBy?: string | null;
    updatedAt?: string | null;
    menus: any[];
}

export interface AuditLogItem {
    id: number;
    companyId?: number | null;
    userId?: number | null;
    userEmail?: string | null;
    userName?: string | null;
    action: string;
    module: string;
    entityType?: string | null;
    entityId?: string | null;
    details?: Record<string, any> | null;
    ipAddress?: string | null;
    createdAt: string;
}

export const customFieldsApi = {
    async listDefinitions(entityType?: DynamicEntityType, includeInactive = false) {
        const { data } = await apiClient.get('/custom-fields/definitions', {
            params: { entityType, includeInactive },
        });
        return data;
    },
    async createDefinition(payload: Partial<CustomFieldDefinition>) {
        const { data } = await apiClient.post('/custom-fields/definitions', payload);
        return data;
    },
    async updateDefinition(id: number, payload: Partial<CustomFieldDefinition>) {
        const { data } = await apiClient.put(`/custom-fields/definitions/${id}`, payload);
        return data;
    },
    async deleteDefinition(id: number) {
        const { data } = await apiClient.delete(`/custom-fields/definitions/${id}`);
        return data;
    },
    async getValues(entityType: DynamicEntityType, recordId: string | number) {
        const { data } = await apiClient.get('/custom-fields/values', {
            params: { entityType, recordId: String(recordId) },
        });
        return data;
    },
    async upsertValues(
        entityType: DynamicEntityType,
        recordId: string | number,
        values: Record<string, any>,
        companyId?: number
    ) {
        const { data } = await apiClient.post('/custom-fields/values', {
            entityType,
            recordId: String(recordId),
            values,
            companyId,
        });
        return data;
    },
};

export const roleMenusApi = {
    async getAll() {
        const { data } = await apiClient.get('/role-menus');
        return data;
    },
    async getByRole(role: string) {
        const { data } = await apiClient.get(`/role-menus/${role}`);
        return data;
    },
    async updateRole(role: string, menus: any[]) {
        const { data } = await apiClient.put(`/role-menus/${role}`, { menus });
        return data;
    },
    async resetRole(role: string) {
        const { data } = await apiClient.post(`/role-menus/${role}/reset`);
        return data;
    },
};

export const auditLogsApi = {
    async list(params?: {
        module?: string;
        action?: string;
        search?: string;
        limit?: number;
        offset?: number;
    }) {
        const { data } = await apiClient.get('/audit-logs', { params });
        return data;
    },
    async stats() {
        const { data } = await apiClient.get('/audit-logs/stats');
        return data;
    },
    async record(payload: {
        action: string;
        module: string;
        entityType?: string;
        entityId?: string | number;
        details?: Record<string, any>;
    }) {
        const { data } = await apiClient.post('/audit-logs', payload);
        return data;
    },
};

export interface AssetInfoItem {
    id: number;
    companyId?: number | null;
    companyName?: string | null;
    deviceId: number;
    assetTypeName?: string | null;
    deviceConfigId?: number | null;
    model?: string | null;
    serialNumber: string;
    boxNo?: string | null;
    configuration?: string | null;
    assignedToEmployeeId?: number | null;
    assignedToName?: string | null;
    assignedToEmail?: string | null;
    previousUserEmployeeId?: number | null;
    previousUserName?: string | null;
    purchaseDate?: string | null;
    warrantyExpiry?: string | null;
    userAssignedDate?: string | null;
    lastReturnDate?: string | null;
    assetStatusEnum: 'available' | 'in_use' | 'maintenance' | 'retired';
    complianceStatus?: string | null;
    encryptionStatus?: string | null;
    batteryLevel?: number | null;
    storageAvailable?: string | null;
    purchaseCost?: number | null;
    currentValue?: number | null;
    depreciationMethod?: 'STRAIGHT_LINE' | 'DECLINING';
    usefulLifeYears?: number | null;
    salvageValue?: number | null;
    createdAt?: string | null;
}

export interface AssetLookups {
    companies: { id: number; name: string }[];
    assetTypes: { id: number; name: string }[];
    deviceConfigs: {
        id: number;
        name: string;
        model?: string;
        configuration?: string;
        ram?: string;
        storage?: string;
    }[];
    employees: { id: number; fullName: string; email: string; companyId?: number }[];
}

export const assetsInfoApi = {
    async lookups() {
        const { data } = await apiClient.get('/assets-info/lookups');
        return data;
    },
    async list(params?: { search?: string; status?: string; compliance?: string }) {
        const { data } = await apiClient.get('/assets-info', { params });
        return data;
    },
    async stats() {
        const { data } = await apiClient.get('/assets-info/stats');
        return data;
    },
    async get(id: number) {
        const { data } = await apiClient.get(`/assets-info/${id}`);
        return data;
    },
    async create(payload: Partial<AssetInfoItem>) {
        const { data } = await apiClient.post('/assets-info', payload);
        return data;
    },
    async update(id: number, payload: Partial<AssetInfoItem>) {
        const { data } = await apiClient.put(`/assets-info/${id}`, payload);
        return data;
    },
    async remove(id: number) {
        const { data } = await apiClient.delete(`/assets-info/${id}`);
        return data;
    },
};
