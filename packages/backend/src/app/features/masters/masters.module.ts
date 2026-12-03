import { Module } from '@nestjs/common';
import { DepartmentModule } from './department/department.module';
import { AssetTypeModule } from './asset-type/asset-type.module';
import { BrandModule } from './brand/brand.module';
import { VendorModule } from './vendor/vendor.module';
import { LicenseModule } from './license/license.module';
import { CompanyInfoModule } from './company-info/company-info.module';
import { RemoteModule } from './remote/remote.module';

@Module({
    imports: [
        DepartmentModule,
        AssetTypeModule,
        BrandModule,
        VendorModule,
        LicenseModule,
        CompanyInfoModule,
        RemoteModule
    ],
})
export class MastersModule { }
