import apiClient from './client';
import type { Center, GradientUpload } from '@/types';

export const getAllCenters = async (): Promise<Center[]> => {
  const response = await apiClient.get('/centers');
  return response.data;
};

export const getCenterById = async (id: string): Promise<Center> => {
  const response = await apiClient.get(`/centers/${id}`);
  return response.data;
};

export const getCenterGradients = async (
  centerId: string,
  limit: number = 20
): Promise<GradientUpload[]> => {
  const response = await apiClient.get(`/centers/${centerId}/gradients`, {
    params: { limit },
  });
  return response.data;
};

export const registerCenter = async (data: {
  center_id: string;
  name: string;
  api_key: string;
  ip_address: string;
}): Promise<Center> => {
  const response = await apiClient.post('/centers/register', data);
  return response.data;
};
