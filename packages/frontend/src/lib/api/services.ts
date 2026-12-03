import { AuthUsersService, EmployeesService, AssetInfoService, AssetTabsService, TicketsService, LicensesService, ReportsService, CompanyService, DepartmentService, AssetTypeService, DeviceConfigService, VendorService, ApplicationService, LicenseMasterService, EmailService, NotificationsService, CountryService } from '@bosvault/shared-services';

export const authService = new AuthUsersService();
export const employeeService = new EmployeesService();
export const assetService = new AssetInfoService();
export const assetTabsService = new AssetTabsService();
export const ticketService = new TicketsService();
export const departmentService = new DepartmentService();
export const assetTypeService = new AssetTypeService();
export const deviceConfigService = new DeviceConfigService();
export const vendorService = new VendorService();
export const applicationService = new ApplicationService();
export const licenseMasterService = new LicenseMasterService();
export const licensesService = new LicensesService();
export const reportsService = new ReportsService();
export const companyService = new CompanyService();
export const emailService = new EmailService();
export const notificationsService = new NotificationsService();
export const countryService = new CountryService();

export const services = {
    auth: authService,
    asset: assetService,
    assetTabs: assetTabsService,
    ticket: ticketService,
    department: departmentService,
    assetType: assetTypeService,
    brand: deviceConfigService,
    vendor: vendorService,
    application: applicationService,
    licenseMaster: licenseMasterService,
    licenses: licensesService,
    reports: reportsService,
    company: companyService,
    email: emailService,
    notifications: notificationsService,
    country: countryService,
};
