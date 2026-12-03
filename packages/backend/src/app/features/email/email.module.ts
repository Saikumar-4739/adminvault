import { Module, forwardRef, Global } from '@nestjs/common';
import { TypeOrmModule } from '@nestjs/typeorm';
import { EmailController } from './email.controller';
import { EmailInfoService } from './email-info.service';
import { AccessRequestEntity } from './entities/access-request.entity';
import { AccessRequestRepository } from './repositories/access-request.repository';
import { AuthUsersModule } from '../auth-users/auth-users.module';

@Global()
@Module({
    imports: [
        TypeOrmModule.forFeature([AccessRequestEntity]),
        forwardRef(() => AuthUsersModule)
    ],
    controllers: [EmailController],
    providers: [
        EmailInfoService,
        AccessRequestRepository
    ],
    exports: [EmailInfoService, AccessRequestRepository]
})
export class EmailModule { }
