export interface Center {
  id: string;
  name: string;
  status: 'online' | 'offline' | 'training' | 'idle';
  dataset_size: number;
  last_heartbeat: string;
  current_round: number;
  ip_address: string;
}

export interface GlobalModel {
  id: number;
  version: string;
  accuracy: number;
  loss: number;
  round_number: number;
  created_at: string;
  client_count: number;
}

export interface TrainingRound {
  round_number: number;
  status: 'pending' | 'in_progress' | 'completed' | 'failed';
  started_at: string;
  completed_at: string;
  client_count: number;
  aggregated_samples: number;
  accuracy: number;
  loss: number;
}

export interface GradientUpload {
  id: number;
  center_id: string;
  center_name: string;
  round_number: number;
  sample_count: number;
  uploaded_at: string;
  file_size: number;
  is_encrypted: boolean;
  dp_epsilon: number;
}

export interface DiagnosisRecord {
  id: number;
  patient_id: string;
  patient_name: string;
  dicom_file: string;
  prediction: number;
  confidence: number;
  diagnosis_note: string;
  created_at: string;
  model_version: string;
}

export interface LogEntry {
  id: string;
  timestamp: string;
  level: 'info' | 'warning' | 'error' | 'debug';
  source: string;
  message: string;
  center_id?: string;
  round_number?: number;
}

export interface DashboardStats {
  total_centers: number;
  online_centers: number;
  current_round: number;
  global_accuracy: number;
  total_training_samples: number;
  total_rounds_completed: number;
  avg_accuracy_history: number[];
  center_stats: CenterStatus[];
}

export interface CenterStatus {
  center_id: string;
  center_name: string;
  status: string;
  contributions: number;
  last_contribution: string;
  local_accuracy: number;
  dataset_size: number;
}

export interface UploadResponse {
  success: boolean;
  record_id: number;
  prediction: number;
  confidence: number;
  message: string;
}

export interface TrainingConfig {
  max_rounds: number;
  target_accuracy: number;
  min_clients: number;
  epsilon: number;
  learning_rate: number;
}
