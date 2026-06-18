import apiClient from './client';
import type { LogEntry } from '@/types';

export interface LogQueryParams {
  page?: number;
  page_size?: number;
  level?: string;
  source?: string;
  center_id?: string;
  round_number?: number;
  start_time?: string;
  end_time?: string;
  keyword?: string;
}

export const searchLogs = async (params: LogQueryParams): Promise<{
  logs: LogEntry[];
  total: number;
}> => {
  const response = await apiClient.get('/logs/search', { params });
  return response.data;
};

export const getLogStats = async (
  start_time?: string,
  end_time?: string
): Promise<{
  total_logs: number;
  by_level: Record<string, number>;
  by_source: Record<string, number>;
  by_center: Record<string, number>;
}> => {
  const response = await apiClient.get('/logs/stats', {
    params: { start_time, end_time },
  });
  return response.data;
};
