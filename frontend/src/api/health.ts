import { http, type HealthResponse } from './baseClient';

export type { HealthResponse };

export const healthApi = {
  getHealth: (): Promise<HealthResponse> => http.general<HealthResponse>('/health'),
};
