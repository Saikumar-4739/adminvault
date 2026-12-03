import { AxiosRequestConfig } from "axios";
import { CommonAxiosService } from "../common-axios-service";
import { GlobalResponse, SendTicketCreatedEmailModel, SendPasswordResetEmailModel, RequestAccessModel } from '@bosvault/shared-models';

export class EmailService extends CommonAxiosService {
    private getURLwithMainEndPoint(childUrl: string) {
        return '/administration/email/' + childUrl;
    }

    async sendTicketCreatedEmail(reqModel: SendTicketCreatedEmailModel, config?: AxiosRequestConfig): Promise<GlobalResponse> {
        return await this.axiosPostCall(this.getURLwithMainEndPoint('sendTicketCreatedEmail'), reqModel, config);
    }

    async sendPasswordResetEmail(reqModel: SendPasswordResetEmailModel, config?: AxiosRequestConfig): Promise<GlobalResponse> {
        return await this.axiosPostCall(this.getURLwithMainEndPoint('sendPasswordResetEmail'), reqModel, config);
    }

    async sendAccessRequestEmail(reqModel: RequestAccessModel, config?: AxiosRequestConfig): Promise<GlobalResponse> {
        return await this.axiosPostCall(this.getURLwithMainEndPoint('sendAccessRequestEmail'), reqModel, config);
    }

    async getAllAccessRequests(config?: AxiosRequestConfig): Promise<GlobalResponse> {
        return await this.axiosGetCall(this.getURLwithMainEndPoint('getAllAccessRequests'), config);
    }
}
