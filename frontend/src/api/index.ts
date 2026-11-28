export { http } from './baseClient';
export { healthApi } from './health';
export type { HealthResponse } from './health';
export * from './financial';
export * from './productivity';
export * from './weeklyReports';

import { healthApi } from './health';
import type { HealthResponse } from './health';

export const api = {
  getHealth: (): Promise<HealthResponse> => healthApi.getHealth(),
};
