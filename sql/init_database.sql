CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

CREATE TABLE IF NOT EXISTS centers (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(100) NOT NULL,
    hospital VARCHAR(200) NOT NULL,
    api_key VARCHAR(100) UNIQUE NOT NULL,
    status VARCHAR(20) DEFAULT 'offline',
    sample_count INTEGER DEFAULT 0,
    local_accuracy FLOAT,
    last_heartbeat TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS global_models (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    version VARCHAR(50) NOT NULL,
    round_number INTEGER NOT NULL,
    accuracy FLOAT,
    model_weights BYTEA,
    metadata JSONB,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS model_versions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    model_id UUID REFERENCES global_models(id),
    version_tag VARCHAR(50) NOT NULL,
    accuracy FLOAT,
    description TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS training_rounds (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    round_number INTEGER NOT NULL,
    status VARCHAR(20) DEFAULT 'pending',
    start_time TIMESTAMP,
    end_time TIMESTAMP,
    global_accuracy FLOAT,
    participating_centers JSONB,
    aggregation_weights JSONB,
    global_model_id UUID REFERENCES global_models(id)
);

CREATE TABLE IF NOT EXISTS gradient_uploads (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    center_id UUID REFERENCES centers(id),
    training_round_id UUID REFERENCES training_rounds(id),
    round_number INTEGER NOT NULL,
    encrypted_gradients BYTEA NOT NULL,
    sample_count INTEGER NOT NULL,
    local_loss FLOAT,
    local_accuracy FLOAT,
    epsilon FLOAT DEFAULT 0.1,
    noise_scale FLOAT,
    uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS diagnosis_records (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID REFERENCES users(id),
    model_id UUID REFERENCES global_models(id),
    file_id VARCHAR(100) NOT NULL,
    patient_id VARCHAR(100),
    has_nodule BOOLEAN,
    nodule_probability FLOAT,
    confidence FLOAT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS users (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    username VARCHAR(50) UNIQUE NOT NULL,
    role VARCHAR(20) NOT NULL,
    password_hash VARCHAR(200) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_training_rounds_number ON training_rounds(round_number);
CREATE INDEX IF NOT EXISTS idx_gradient_uploads_round ON gradient_uploads(round_number);
CREATE INDEX IF NOT EXISTS idx_gradient_uploads_center ON gradient_uploads(center_id);
CREATE INDEX IF NOT EXISTS idx_diagnosis_records_patient ON diagnosis_records(patient_id);
CREATE INDEX IF NOT EXISTS idx_global_models_round ON global_models(round_number);

INSERT INTO centers (name, hospital, api_key, status) VALUES
('center-a', '北京协和医院', 'api-key-center-a-001', 'offline'),
('center-b', '上海瑞金医院', 'api-key-center-b-002', 'offline'),
('center-c', '广州中山医院', 'api-key-center-c-003', 'offline')
ON CONFLICT (api_key) DO NOTHING;

INSERT INTO users (username, role, password_hash) VALUES
('admin', 'admin', '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewYGyJkH.RFdM5uW')
ON CONFLICT (username) DO NOTHING;
