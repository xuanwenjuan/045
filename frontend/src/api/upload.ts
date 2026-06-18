import apiClient from './client';
import type { UploadResponse, DiagnosisRecord } from '@/types';

export const uploadDicom = async (
  file: File,
  patientId: string,
  patientName: string
): Promise<UploadResponse> => {
  const formData = new FormData();
  formData.append('file', file);
  formData.append('patient_id', patientId);
  formData.append('patient_name', patientName);

  const response = await apiClient.post('/upload/dicom', formData, {
    headers: {
      'Content-Type': 'multipart/form-data',
    },
    timeout: 60000,
  });
  return response.data;
};

export const getDiagnosisHistory = async (
  page: number = 1,
  pageSize: number = 10
): Promise<{ records: DiagnosisRecord[]; total: number }> => {
  const response = await apiClient.get('/upload/history', {
    params: { page, page_size: pageSize },
  });
  return response.data;
};

export const getDiagnosisRecord = async (id: number): Promise<DiagnosisRecord> => {
  const response = await apiClient.get(`/upload/record/${id}`);
  return response.data;
};
