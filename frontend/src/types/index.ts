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

export interface QualityAssessment {
  has_data: boolean;
  total_clients: number;
  accepted_clients: number;
  rejected_clients: number;
  rejection_rate: number;
  per_client: QualityPerClient[];
  methods: {
    z_score: ZScoreDetail;
    iqr: IQRDetail;
    cosine_similarity: CosineDetail;
  };
}

export interface QualityPerClient {
  client_id: string;
  gradient_norm: number;
  z_score: number;
  cosine_similarity: number;
  is_accepted: boolean;
  reject_reasons: string[];
  layer_norms: Record<string, number>;
  sample_count: number;
}

export interface ZScoreDetail {
  method: string;
  norms: number[];
  mean_norm: number;
  std_norm: number;
  z_scores: number[];
  threshold: number;
}

export interface IQRDetail {
  method: string;
  norms: number[];
  q1: number;
  q3: number;
  iqr: number;
  lower_bound: number;
  upper_bound: number;
}

export interface CosineDetail {
  method: string;
  cosine_similarities: number[];
  threshold: number;
}

export interface DriftRecord {
  center_id: string;
  round_number: number;
  wasserstein_distance: number;
  drift_level: 'none' | 'mild' | 'moderate' | 'severe';
  is_drifted: boolean;
  statistics_current: FeatureStatistics;
  statistics_reference: FeatureStatistics;
}

export interface FeatureStatistics {
  mean: number;
  std: number;
  min: number;
  max: number;
  median: number;
  skewness: number;
}

export interface DriftAnalysis {
  drift_trend: DriftRecord[];
  total_records: number;
}

export interface ConvergenceAnalysis {
  accuracy_history: number[];
  loss_history: number[];
  convergence: ConvergenceMetrics;
  current_round: number;
}

export interface ConvergenceMetrics {
  is_converged: boolean;
  convergence_rate: number;
  accuracy_variance: number;
  last_improvement: number;
  loss_variance?: number;
  loss_trend?: number;
}

export interface SplitNNParty {
  party_id: string;
  feature_type: string;
  feature_dim: number;
  parameter_count: number;
  is_active: boolean;
}

export interface SplitNNStatus {
  active_parties: string[];
  feature_dims: number[];
  parties: SplitNNParty[];
  current_round: number;
}
