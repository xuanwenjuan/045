import apiClient from './client';
import type { DashboardStats, TrainingRound, GlobalModel, CenterStatus } from '@/types';

export const getDashboardStats = async (): Promise<DashboardStats> => {
  const response = await apiClient.get('/dashboard/stats');
  return response.data;
};

export const getAccuracyHistory = async (): Promise<{ round: number; accuracy: number }[]> => {
  const response = await apiClient.get('/dashboard/accuracy-history');
  return response.data;
};

export const getCurrentModel = async (): Promise<GlobalModel> => {
  const response = await apiClient.get('/models/current');
  return response.data;
};

export const getCenterStatuses = async (): Promise<CenterStatus[]> => {
  const response = await apiClient.get('/centers/status');
  return response.data;
};

export const getRecentRounds = async (limit: number = 10): Promise<TrainingRound[]> => {
  const response = await apiClient.get('/training/rounds', { params: { limit } });
  return response.data;
};
