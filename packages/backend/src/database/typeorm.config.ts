import { ConfigService } from '@nestjs/config';
import { TypeOrmModuleAsyncOptions, TypeOrmModuleOptions } from '@nestjs/typeorm';
import * as dotenv from 'dotenv';
import * as path from 'path';

const envName = process.env.NODE_ENV === 'production' ? 'live' : 'dev';
dotenv.config({ path: path.resolve(process.cwd(), `documents/environments/${envName}.env`), override: true });

export const typeOrmAsyncConfig: TypeOrmModuleAsyncOptions = {
    inject: [ConfigService],
    useFactory: async (configService: ConfigService): Promise<TypeOrmModuleOptions> => {
        return {
            type: 'mysql',
            host: configService.get<string>('DB_HOST', ''),
            port: configService.get<number>('DB_PORT', 3306),
            username: configService.get<string>('DB_USERNAME', ''),
            password: configService.get<string>('DB_PASSWORD', ''),
            database: configService.get<string>('DB_DATABASE', ''),
            synchronize: configService.get<string>('NODE_ENV') !== 'production', // auto-create tables in dev on a fresh MySQL DB
            logging: configService.get<string>('NODE_ENV') !== 'production',
            autoLoadEntities: true,
        };
    },
};
