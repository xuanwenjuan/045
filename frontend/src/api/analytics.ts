import apiClient from './client';
import type {
  QualityAssessment,
  DriftAnalysis,
  ConvergenceAnalysis,
  SplitNNStatus,
} from '@/types';

export const getQualityAssessment = async (roundNumber?: number): Promise<QualityAssessment> => {
  const params = roundNumber ? { round_number: roundNumber } : {};
  const response = await apiClient.get('/training/quality-assessment', { params });
  return response.data;
};

export const getDriftAnalysis = async (
  centerId?: string,
  lastN: number = 20
): Promise<DriftAnalysis> => {
  const params: Record<string, any> = { last_n: lastN };
  if (centerId) params.center_id = centerId;
  const response = await apiClient.get('/training/drift-analysis', { params });
  return response.data;
};

export const getConvergenceAnalysis = async (): Promise<ConvergenceAnalysis> => {
  const response = await apiClient.get('/training/convergence');
  return response.data;
};

export const getSplitNNStatus = async (): Promise<SplitNNStatus> => {
  const response = await apiClient.get('/training/splitnn/status');
  return response.data;
};

export const activateSplitNNParties = async (parties: string[]): Promise<{
  success: boolean;
  message: string;
  active_parties: string[];
}> => {
  const response = await apiClient.post('/training/splitnn/activate-parties', parties);
  return response.data;
};
