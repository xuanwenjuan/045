<template>
  <div class="models-page">
    <div class="page-header">
      <div>
        <h1 class="page-title">模型管理</h1>
        <p class="page-subtitle">查看和管理联邦训练生成的所有模型版本</p>
      </div>
    </div>

    <div v-if="trainingStore.currentModel" class="current-model-section">
      <div class="section-card">
        <div class="card-header">
          <div class="card-title">
            <el-icon :size="20" color="#00B42A"><Star /></el-icon>
            <span>当前生产模型</span>
          </div>
          <el-tag type="success" effect="dark" size="large">
            已部署
          </el-tag>
        </div>

        <div class="current-model-content">
          <div class="model-main-info">
            <div class="model-version">
              <span class="version-label">版本</span>
              <span class="version-value">{{ trainingStore.currentModel.version }}</span>
            </div>
            <div class="model-metrics">
              <div class="metric-item">
                <span class="metric-value accuracy">{{ (trainingStore.currentModel.accuracy * 100).toFixed(2) }}%</span>
                <span class="metric-label">准确率</span>
              </div>
              <div class="metric-item">
                <span class="metric-value">{{ trainingStore.currentModel.loss.toFixed(4) }}</span>
                <span class="metric-label">损失值</span>
              </div>
              <div class="metric-item">
                <span class="metric-value">{{ trainingStore.currentModel.client_count }}</span>
                <span class="metric-label">参与中心</span>
              </div>
              <div class="metric-item">
                <span class="metric-value">R{{ trainingStore.currentModel.round_number }}</span>
                <span class="metric-label">训练轮次</span>
              </div>
            </div>
          </div>
          <div class="model-actions">
            <el-button type="primary" :icon="Download" size="large">
              下载模型
            </el-button>
            <el-button :icon="Refresh" size="large" @click="trainingStore.fetchStatus()">
              刷新
            </el-button>
          </div>
        </div>

        <div class="model-meta">
          <div class="meta-item">
            <span class="meta-label">创建时间</span>
            <span class="meta-value">{{ formatDate(trainingStore.currentModel.created_at) }}</span>
          </div>
          <div class="meta-item">
            <span class="meta-label">模型大小</span>
            <span class="meta-value">44.8 MB</span>
          </div>
          <div class="meta-item">
            <span class="meta-label">基础架构</span>
            <span class="meta-value">ResNet18</span>
          </div>
          <div class="meta-item">
            <span class="meta-label">差分隐私</span>
            <span class="meta-value">ε = 0.1</span>
          </div>
        </div>
      </div>
    </div>

    <div class="section-card">
      <div class="card-header">
        <div class="card-title">
          <el-icon :size="18"><Collection /></el-icon>
          <span>历史版本</span>
        </div>
      </div>

      <el-table :data="modelsData" v-loading="loadingModels" stripe>
        <el-table-column label="版本" width="140">
          <template #default="{ row }">
            <div class="version-cell">
              <el-tag v-if="row.round_number === trainingStore.currentModel?.round_number" type="success" effect="dark" size="small">
                {{ row.version }} (当前)
              </el-tag>
              <el-tag v-else type="info" size="small">
                {{ row.version }}
              </el-tag>
            </div>
          </template>
        </el-table-column>
        <el-table-column label="训练轮次" width="120">
          <template #default="{ row }">
            R{{ row.round_number }}
          </template>
        </el-table-column>
        <el-table-column label="准确率" width="120">
          <template #default="{ row }">
            <span class="accuracy-text">{{ (row.accuracy * 100).toFixed(2) }}%</span>
          </template>
        </el-table-column>
        <el-table-column label="损失值" width="120">
          <template #default="{ row }">
            {{ row.loss.toFixed(4) }}
          </template>
        </el-table-column>
        <el-table-column label="参与中心数" width="120">
          <template #default="{ row }">
            {{ row.client_count }}
          </template>
        </el-table-column>
        <el-table-column label="创建时间" width="180">
          <template #default="{ row }">
            {{ formatDate(row.created_at) }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="120">
          <template #default="{ row }">
            <el-button-group>
              <el-button
                type="primary"
                link
                size="small"
                :icon="Download"
                @click="handleDownload(row.version)"
              >
                下载
              </el-button>
            </el-button-group>
          </template>
        </el-table-column>
      </el-table>

      <div class="pagination-wrapper">
        <el-pagination
          v-model:current-page="page"
          v-model:page-size="pageSize"
          :total="totalModels"
          :page-sizes="[10, 20, 50]"
          layout="total, sizes, prev, pager, next, jumper"
          @size-change="loadModels"
          @current-change="loadModels"
        />
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue';
import { ElMessage } from 'element-plus';
import { Star, Download, Refresh, Collection } from '@element-plus/icons-vue';
import { useTrainingStore } from '@/stores/training';
import { getModelVersions, downloadModel } from '@/api/training';
import type { GlobalModel } from '@/types';

const trainingStore = useTrainingStore();

const loadingModels = ref(false);
const modelsData = ref<GlobalModel[]>([]);
const page = ref(1);
const pageSize = ref(10);
const totalModels = ref(0);

const loadModels = async () => {
  loadingModels.value = true;
  try {
    const response = await getModelVersions(page.value, pageSize.value);
    modelsData.value = response.models;
    totalModels.value = response.total;
  } catch (error) {
    console.error('Failed to load models:', error);
  } finally {
    loadingModels.value = false;
  }
};

const handleDownload = async (version: string) => {
  try {
    const blob = await downloadModel(version);
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `model_${version}.pt`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    window.URL.revokeObjectURL(url);
    ElMessage.success('模型下载已开始');
  } catch (error) {
    console.error('Download failed:', error);
  }
};

const formatDate = (dateStr: string) => {
  return new Date(dateStr).toLocaleString('zh-CN');
};

onMounted(() => {
  loadModels();
});
</script>

<style scoped>
.models-page {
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

.current-model-content {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 24px;
}

.model-main-info {
  flex: 1;
}

.model-version {
  display: flex;
  align-items: baseline;
  gap: 12px;
  margin-bottom: 20px;
}

.version-label {
  font-size: 14px;
  color: #86909C;
}

.version-value {
  font-size: 36px;
  font-weight: 700;
  color: #165DFF;
  font-family: 'SF Mono', monospace;
}

.model-metrics {
  display: flex;
  gap: 40px;
}

.metric-item {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.metric-value {
  font-size: 28px;
  font-weight: 700;
  color: #fff;
  font-family: 'SF Mono', monospace;
}

.metric-value.accuracy {
  color: #00B42A;
}

.metric-label {
  font-size: 12px;
  color: #86909C;
}

.model-actions {
  display: flex;
  gap: 12px;
}

.model-meta {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 20px;
  padding-top: 20px;
  border-top: 1px solid rgba(255, 255, 255, 0.06);
}

.meta-item {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.meta-label {
  font-size: 12px;
  color: #86909C;
}

.meta-value {
  font-size: 14px;
  font-weight: 500;
  color: #e0e0e0;
  font-family: 'SF Mono', monospace;
}

.version-cell {
  display: flex;
  align-items: center;
}

.accuracy-text {
  color: #00B42A;
  font-weight: 600;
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
  .current-model-content {
    flex-direction: column;
    gap: 20px;
  }
  .model-meta {
    grid-template-columns: repeat(2, 1fr);
  }
}
</style>
