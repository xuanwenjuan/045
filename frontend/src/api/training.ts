import apiClient from './client';
import type { TrainingConfig, TrainingRound, GlobalModel, GradientUpload } from '@/types';

export const startTraining = async (config: TrainingConfig): Promise<{ success: boolean; message: string }> => {
  const response = await apiClient.post('/training/start', config);
  return response.data;
};

export const stopTraining = async (): Promise<{ success: boolean; message: string }> => {
  const response = await apiClient.post('/training/stop');
  return response.data;
};

export const getTrainingStatus = async (): Promise<{
  is_running: boolean;
  current_round: number;
  status: string;
  message: string;
}> => {
  const response = await apiClient.get('/training/status');
  return response.data;
};

export const getTrainingRounds = async (
  page: number = 1,
  pageSize: number = 20
): Promise<{ rounds: TrainingRound[]; total: number }> => {
  const response = await apiClient.get('/training/rounds', {
    params: { page, page_size: pageSize },
  });
  return response.data;
};

export const getRoundDetail = async (roundNumber: number): Promise<{
  round: TrainingRound;
  gradients: GradientUpload[];
  aggregated_model: GlobalModel;
}> => {
  const response = await apiClient.get(`/training/round/${roundNumber}`);
  return response.data;
};

export const getModelVersions = async (
  page: number = 1,
  pageSize: number = 20
): Promise<{ models: GlobalModel[]; total: number }> => {
  const response = await apiClient.get('/models', {
    params: { page, page_size: pageSize },
  });
  return response.data;
};

export const downloadModel = async (version: string): Promise<Blob> => {
  const response = await apiClient.get(`/models/${version}/download`, {
    responseType: 'blob',
  });
  return response.data;
};
