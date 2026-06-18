<template>
  <div class="upload-page">
    <div class="page-header">
      <div>
        <h1 class="page-title">影像上传</h1>
        <p class="page-subtitle">上传DICOM格式的CT影像，使用联邦训练模型进行肺结节辅助诊断</p>
      </div>
    </div>

    <div class="content-grid">
      <div class="upload-section">
        <div class="section-card">
          <div class="card-header">
            <div class="card-title">
              <el-icon :size="18"><Upload /></el-icon>
              <span>上传DICOM影像</span>
            </div>
          </div>

          <el-form :model="form" label-width="100px" class="upload-form">
            <el-form-item label="患者ID" prop="patientId">
              <el-input
                v-model="form.patientId"
                placeholder="请输入患者ID"
                size="large"
              />
            </el-form-item>

            <el-form-item label="患者姓名" prop="patientName">
              <el-input
                v-model="form.patientName"
                placeholder="请输入患者姓名"
                size="large"
              />
            </el-form-item>

            <el-form-item label="影像文件" required>
              <div
                class="upload-area"
                :class="{ 'has-file': selectedFile, 'dragover': isDragging }"
                @click="triggerFileInput"
                @dragover.prevent="isDragging = true"
                @dragleave="isDragging = false"
                @drop.prevent="handleDrop"
              >
                <input
                  ref="fileInput"
                  type="file"
                  accept=".dcm"
                  style="display: none"
                  @change="handleFileSelect"
                />
                <div v-if="!selectedFile" class="upload-placeholder">
                  <el-icon :size="48" class="upload-icon"><Plus /></el-icon>
                  <p class="upload-text">点击或拖拽DICOM文件到此处上传</p>
                  <p class="upload-hint">支持 .dcm 格式，最大 50MB</p>
                </div>
                <div v-else class="file-info">
                  <el-icon :size="24" class="file-icon"><Document /></el-icon>
                  <div class="file-details">
                    <span class="file-name">{{ selectedFile.name }}</span>
                    <span class="file-size">{{ formatFileSize(selectedFile.size) }}</span>
                  </div>
                  <el-button
                    type="danger"
                    :icon="Delete"
                    circle
                    size="small"
                    @click.stop="clearFile"
                  />
                </div>
              </div>
            </el-form-item>

            <el-form-item>
              <el-button
                type="primary"
                size="large"
                :loading="uploading"
                :disabled="!selectedFile || !form.patientId || !form.patientName"
                @click="handleUpload"
              >
                {{ uploading ? '分析中...' : '开始诊断分析' }}
              </el-button>
              <el-button size="large" @click="resetForm">重置</el-button>
            </el-form-item>
          </el-form>
        </div>

        <div v-if="result" class="section-card result-card">
          <div class="card-header">
            <div class="card-title">
              <el-icon :size="18" :class="resultIconClass"><component :is="resultIcon" /></el-icon>
              <span>诊断结果</span>
            </div>
            <el-tag :type="resultTagType" size="large" effect="dark">
              {{ resultText }}
            </el-tag>
          </div>

          <div class="result-stats">
            <div class="result-item">
              <span class="result-label">预测类别</span>
              <span class="result-value">{{ result.prediction === 1 ? '存在肺结节' : '无肺结节' }}</span>
            </div>
            <div class="result-item">
              <span class="result-label">置信度</span>
              <span class="result-value confidence">{{ (result.confidence * 100).toFixed(2) }}%</span>
            </div>
            <div class="result-item">
              <span class="result-label">使用模型</span>
              <span class="result-value">{{ trainingStore.currentModel?.version || 'v1.0' }}</span>
            </div>
            <div class="result-item">
              <span class="result-label">诊断时间</span>
              <span class="result-value">{{ new Date().toLocaleString('zh-CN') }}</span>
            </div>
          </div>

          <div class="result-note">
            <el-alert
              title="诊断说明"
              type="info"
              :closable="false"
              show-icon
            >
              <p>本结果为AI辅助诊断，仅供临床参考，最终诊断请由专业医师确认。</p>
            </el-alert>
          </div>
        </div>
      </div>

      <div class="viewer-section">
        <div class="section-card">
          <div class="card-header">
            <div class="card-title">
              <el-icon :size="18"><Picture /></el-icon>
              <span>DICOM影像预览</span>
            </div>
            <div v-if="viewerReady" class="viewer-actions">
              <el-button-group>
                <el-button size="small" @click="resetWindow">
                  <el-icon><RefreshRight /></el-icon>
                  重置窗宽窗位
                </el-button>
              </el-button-group>
            </div>
          </div>
          <DicomViewer ref="dicomViewerRef" :file="selectedFile" />
        </div>
      </div>
    </div>

    <div class="section-card history-section">
      <div class="card-header">
        <div class="card-title">
          <el-icon :size="18"><Timer /></el-icon>
          <span>诊断历史</span>
        </div>
      </div>

      <el-table :data="historyRecords" v-loading="loadingHistory" stripe>
        <el-table-column prop="id" label="ID" width="80" />
        <el-table-column prop="patient_id" label="患者ID" width="120" />
        <el-table-column prop="patient_name" label="患者姓名" width="120" />
        <el-table-column label="预测结果" width="140">
          <template #default="{ row }">
            <el-tag :type="row.prediction === 1 ? 'danger' : 'success'" size="small">
              {{ row.prediction === 1 ? '存在肺结节' : '无肺结节' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="置信度" width="120">
          <template #default="{ row }">
            <span class="confidence-value">{{ (row.confidence * 100).toFixed(1) }}%</span>
          </template>
        </el-table-column>
        <el-table-column prop="model_version" label="模型版本" width="120" />
        <el-table-column prop="created_at" label="诊断时间" width="180">
          <template #default="{ row }">
            {{ formatDate(row.created_at) }}
          </template>
        </el-table-column>
      </el-table>

      <div class="pagination-wrapper">
        <el-pagination
          v-model:current-page="page"
          v-model:page-size="pageSize"
          :total="totalRecords"
          :page-sizes="[10, 20, 50]"
          layout="total, sizes, prev, pager, next, jumper"
          @size-change="loadHistory"
          @current-change="loadHistory"
        />
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted, computed } from 'vue';
import { ElMessage } from 'element-plus';
import {
  Upload,
  Plus,
  Document,
  Delete,
  Picture,
  Timer,
  RefreshRight,
  SuccessFilled,
  WarningFilled,
} from '@element-plus/icons-vue';
import { useTrainingStore } from '@/stores/training';
import { uploadDicom, getDiagnosisHistory } from '@/api/upload';
import type { DiagnosisRecord, UploadResponse } from '@/types';
import DicomViewer from '@/components/DicomViewer.vue';

const trainingStore = useTrainingStore();

const form = reactive({
  patientId: '',
  patientName: '',
});

const fileInput = ref<HTMLInputElement>();
const dicomViewerRef = ref<InstanceType<typeof DicomViewer>>();
const selectedFile = ref<File | null>(null);
const isDragging = ref(false);
const uploading = ref(false);
const result = ref<UploadResponse | null>(null);
const viewerReady = ref(false);

const loadingHistory = ref(false);
const historyRecords = ref<DiagnosisRecord[]>([]);
const page = ref(1);
const pageSize = ref(10);
const totalRecords = ref(0);

const resultIcon = computed(() => {
  if (!result.value) return null;
  return result.value.prediction === 1 ? WarningFilled : SuccessFilled;
});

const resultIconClass = computed(() => {
  if (!result.value) return '';
  return result.value.prediction === 1 ? 'icon-danger' : 'icon-success';
});

const resultTagType = computed(() => {
  if (!result.value) return 'info';
  return result.value.prediction === 1 ? 'danger' : 'success';
});

const resultText = computed(() => {
  if (!result.value) return '';
  return result.value.prediction === 1 ? '高风险' : '低风险';
});

const triggerFileInput = () => {
  fileInput.value?.click();
};

const handleFileSelect = (e: Event) => {
  const target = e.target as HTMLInputElement;
  if (target.files && target.files[0]) {
    selectedFile.value = target.files[0];
    result.value = null;
    viewerReady.value = true;
  }
};

const handleDrop = (e: DragEvent) => {
  isDragging.value = false;
  if (e.dataTransfer?.files && e.dataTransfer.files[0]) {
    const file = e.dataTransfer.files[0];
    if (file.name.endsWith('.dcm') || file.type === 'application/dicom') {
      selectedFile.value = file;
      result.value = null;
      viewerReady.value = true;
    } else {
      ElMessage.error('请上传DICOM格式文件');
    }
  }
};

const clearFile = () => {
  selectedFile.value = null;
  result.value = null;
  viewerReady.value = false;
  if (fileInput.value) {
    fileInput.value.value = '';
  }
};

const handleUpload = async () => {
  if (!selectedFile.value || !form.patientId || !form.patientName) return;

  uploading.value = true;
  try {
    result.value = await uploadDicom(selectedFile.value, form.patientId, form.patientName);
    ElMessage.success('诊断完成');
    loadHistory();
  } catch (error: any) {
    console.error('Upload failed:', error);
  } finally {
    uploading.value = false;
  }
};

const resetForm = () => {
  form.patientId = '';
  form.patientName = '';
  clearFile();
};

const resetWindow = () => {
  dicomViewerRef.value?.parseDicom(selectedFile.value!);
};

const loadHistory = async () => {
  loadingHistory.value = true;
  try {
    const response = await getDiagnosisHistory(page.value, pageSize.value);
    historyRecords.value = response.records;
    totalRecords.value = response.total;
  } catch (error) {
    console.error('Failed to load history:', error);
  } finally {
    loadingHistory.value = false;
  }
};

const formatFileSize = (bytes: number) => {
  if (bytes < 1024) return bytes + ' B';
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(2) + ' KB';
  return (bytes / (1024 * 1024)).toFixed(2) + ' MB';
};

const formatDate = (dateStr: string) => {
  return new Date(dateStr).toLocaleString('zh-CN');
};

onMounted(() => {
  loadHistory();
});
</script>

<style scoped>
.upload-page {
  display: flex;
  flex-direction: column;
  gap: 24px;
}

.page-header {
  margin-bottom: 4px;
}

.page-title {
  margin: 0 0 4px 0;
  font-size: 28px;
  font-weight: 700;
  color: #fff;
  letter-spacing: -0.5px;
}

.page-subtitle {
  margin: 0;
  font-size: 14px;
  color: #86909C;
}

.content-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 20px;
}

.section-card {
  background: linear-gradient(135deg, rgba(30, 35, 50, 0.95) 0%, rgba(20, 25, 40, 0.9) 100%);
  border-radius: 12px;
  padding: 24px;
  border: 1px solid rgba(255, 255, 255, 0.08);
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
  padding-bottom: 12px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.06);
}

.card-title {
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 16px;
  font-weight: 600;
  color: #fff;
}

.card-title .icon-success {
  color: #00B42A;
}

.card-title .icon-danger {
  color: #F53F3F;
}

.upload-section {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.upload-form {
  margin-top: 10px;
}

.upload-area {
  width: 100%;
  min-height: 160px;
  border: 2px dashed rgba(255, 255, 255, 0.1);
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  transition: all 0.3s ease;
  background: rgba(0, 0, 0, 0.1);
}

.upload-area:hover,
.upload-area.dragover {
  border-color: #165DFF;
  background: rgba(22, 93, 255, 0.05);
}

.upload-area.has-file {
  border-style: solid;
  border-color: rgba(0, 180, 42, 0.3);
  background: rgba(0, 180, 42, 0.05);
}

.upload-placeholder {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 12px;
  color: #86909C;
}

.upload-icon {
  color: #4E5969;
}

.upload-text {
  margin: 0;
  font-size: 14px;
  color: #e0e0e0;
}

.upload-hint {
  margin: 0;
  font-size: 12px;
  color: #4E5969;
}

.file-info {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 16px 24px;
}

.file-icon {
  color: #165DFF;
}

.file-details {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.file-name {
  font-size: 14px;
  font-weight: 600;
  color: #fff;
}

.file-size {
  font-size: 12px;
  color: #86909C;
}

.result-card {
  border: 1px solid rgba(0, 180, 42, 0.2);
}

.result-stats {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16px;
  margin-bottom: 20px;
}

.result-item {
  display: flex;
  flex-direction: column;
  gap: 4px;
  padding: 12px;
  background: rgba(0, 0, 0, 0.2);
  border-radius: 8px;
}

.result-label {
  font-size: 12px;
  color: #86909C;
}

.result-value {
  font-size: 16px;
  font-weight: 600;
  color: #fff;
}

.result-value.confidence {
  color: #165DFF;
  font-size: 20px;
}

.viewer-section {
  display: flex;
  flex-direction: column;
}

.viewer-actions {
  display: flex;
  gap: 8px;
}

.history-section {
  display: flex;
  flex-direction: column;
}

.confidence-value {
  font-weight: 600;
  color: #165DFF;
  font-family: 'SF Mono', monospace;
}

.pagination-wrapper {
  display: flex;
  justify-content: flex-end;
  margin-top: 20px;
}

:deep(.el-table) {
  --el-table-bg-color: transparent;
  --el-table-tr-bg-color: transparent;
  --el-table-header-bg-color: rgba(0, 0, 0, 0.2);
  --el-table-row-hover-bg-color: rgba(22, 93, 255, 0.05);
  --el-table-border-color: rgba(255, 255, 255, 0.06);
  --el-table-text-color: #e0e0e0;
  --el-table-header-text-color: #86909C;
}

:deep(.el-pagination) {
  --el-pagination-color: #86909C;
  --el-pagination-hover-color: #165DFF;
  --el-pagination-button-bg-color: rgba(0, 0, 0, 0.2);
  --el-pagination-button-border-color: rgba(255, 255, 255, 0.1);
}

@media (max-width: 1200px) {
  .content-grid {
    grid-template-columns: 1fr;
  }
}
</style>
