<template>
  <div class="training-page">
    <div class="page-header">
      <div>
        <h1 class="page-title">训练监控</h1>
        <p class="page-subtitle">控制和监控联邦学习训练过程，查看各轮次训练详情</p>
      </div>
      <div class="header-actions">
        <el-button
          v-if="!trainingStore.isRunning"
          type="primary"
          size="large"
          :icon="VideoPlay"
          :loading="trainingStore.loading"
          @click="showStartDialog = true"
        >
          开始训练
        </el-button>
        <el-button
          v-else
          type="danger"
          size="large"
          :icon="VideoPause"
          :loading="trainingStore.loading"
          @click="handleStopTraining"
        >
          停止训练
        </el-button>
      </div>
    </div>

    <div class="status-overview">
      <div class="status-item main-status">
        <div class="status-indicator" :class="{ running: trainingStore.isRunning }"></div>
        <div>
          <div class="status-label">训练状态</div>
          <div class="status-value">{{ statusText }}</div>
        </div>
      </div>
      <div class="status-item">
        <div class="status-icon blue"><Cpu /></div>
        <div>
          <div class="status-label">当前轮次</div>
          <div class="status-value highlight">{{ trainingStore.currentRound }}</div>
        </div>
      </div>
      <div class="status-item">
        <div class="status-icon green"><Target /></div>
        <div>
          <div class="status-label">最新准确率</div>
          <div class="status-value highlight">{{ (trainingStore.currentModel?.accuracy || 0) * 100 }}%</div>
        </div>
      </div>
      <div class="status-item">
        <div class="status-icon orange"><Clock /></div>
        <div>
          <div class="status-label">已运行</div>
          <div class="status-value">{{ trainingStore.currentRound }} 轮</div>
        </div>
      </div>
    </div>

    <div class="content-grid">
      <div class="chart-section">
        <AccuracyChart
          :data="trainingStore.accuracyHistory"
          title="全局模型准确率趋势"
          height="400px"
        />
      </div>

      <div class="centers-training-status">
        <div class="section-card">
          <div class="card-header">
            <div class="card-title">
              <el-icon :size="18"><OfficeBuilding /></el-icon>
              <span>各中心训练状态</span>
            </div>
          </div>
          <div class="center-list">
            <div
              v-for="center in trainingStore.centerStatuses"
              :key="center.center_id"
              class="center-row"
            >
              <div class="center-info">
                <div class="status-dot" :class="`status-${center.status.toLowerCase()}`"></div>
                <div>
                  <div class="center-name">{{ center.center_name }}</div>
                  <div class="center-id">{{ center.center_id }}</div>
                </div>
              </div>
              <div class="center-progress">
                <div class="accuracy-display">
                  <span class="accuracy-value">{{ (center.local_accuracy * 100).toFixed(1) }}%</span>
                  <span class="accuracy-label">本地准确率</span>
                </div>
                <el-progress
                  :percentage="center.local_accuracy * 100"
                  :color="progressColor(center.local_accuracy)"
                  :show-text="false"
                  stroke-width="6"
                />
              </div>
              <div class="center-contributions">
                <span class="contribution-count">{{ center.contributions }}</span>
                <span class="contribution-label">贡献轮次</span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>

    <div class="section-card rounds-section">
      <div class="card-header">
        <div class="card-title">
          <el-icon :size="18"><List /></el-icon>
          <span>训练轮次历史</span>
        </div>
      </div>

      <el-table :data="roundsData" v-loading="loadingRounds" stripe>
        <el-table-column label="轮次" width="100">
          <template #default="{ row }">
            <el-tag type="primary" effect="dark" size="small">
              R{{ row.round_number }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="120">
          <template #default="{ row }">
            <el-tag :type="statusTagType(row.status)" effect="dark" size="small">
              {{ statusTextMap[row.status] || row.status }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="参与中心数" width="120">
          <template #default="{ row }">
            <span class="highlight">{{ row.client_count }}</span>
          </template>
        </el-table-column>
        <el-table-column label="聚合样本数" width="140">
          <template #default="{ row }">
            {{ row.aggregated_samples?.toLocaleString() || '-' }}
          </template>
        </el-table-column>
        <el-table-column label="准确率" width="120">
          <template #default="{ row }">
            <span v-if="row.accuracy" class="accuracy-text">
              {{ (row.accuracy * 100).toFixed(2) }}%
            </span>
            <span v-else>-</span>
          </template>
        </el-table-column>
        <el-table-column label="损失值" width="120">
          <template #default="{ row }">
            {{ row.loss ? row.loss.toFixed(4) : '-' }}
          </template>
        </el-table-column>
        <el-table-column label="开始时间" width="180">
          <template #default="{ row }">
            {{ formatDate(row.started_at) }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="100">
          <template #default="{ row }">
            <el-button
              type="primary"
              link
              size="small"
              :disabled="row.status !== 'completed'"
            >
              详情
            </el-button>
          </template>
        </el-table-column>
      </el-table>

      <div class="pagination-wrapper">
        <el-pagination
          v-model:current-page="roundsPage"
          v-model:page-size="roundsPageSize"
          :total="totalRounds"
          :page-sizes="[10, 20, 50]"
          layout="total, sizes, prev, pager, next, jumper"
          @size-change="loadRounds"
          @current-change="loadRounds"
        />
      </div>
    </div>

    <el-dialog
      v-model="showStartDialog"
      title="开始联邦训练"
      width="500px"
      :close-on-click-modal="false"
    >
      <el-form :model="trainingConfig" label-width="140px" class="config-form">
        <el-form-item label="最大训练轮次">
          <el-input-number
            v-model="trainingConfig.max_rounds"
            :min="1"
            :max="100"
            size="large"
            style="width: 100%"
          />
        </el-form-item>
        <el-form-item label="目标准确率">
          <el-slider
            v-model="trainingConfig.target_accuracy"
            :min="0.5"
            :max="0.99"
            :step="0.01"
            :format-tooltip="(v) => `${(v * 100).toFixed(0)}%`"
          />
          <div class="slider-value">{{ (trainingConfig.target_accuracy * 100).toFixed(0) }}%</div>
        </el-form-item>
        <el-form-item label="最少参与中心数">
          <el-input-number
            v-model="trainingConfig.min_clients"
            :min="1"
            :max="3"
            size="large"
            style="width: 100%"
          />
        </el-form-item>
        <el-form-item label="差分隐私ε">
          <el-input
            v-model="trainingConfig.epsilon"
            size="large"
            disabled
          />
          <div class="form-tip">固定为 0.1，符合隐私保护要求</div>
        </el-form-item>
        <el-form-item label="学习率">
          <el-input
            v-model="trainingConfig.learning_rate"
            size="large"
          />
        </el-form-item>
      </el-form>

      <template #footer>
        <el-button @click="showStartDialog = false" size="large">取消</el-button>
        <el-button
          type="primary"
          size="large"
          :loading="trainingStore.loading"
          @click="handleStartTraining"
        >
          确认开始
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted } from 'vue';
import { ElMessage, ElMessageBox } from 'element-plus';
import {
  VideoPlay,
  VideoPause,
  Cpu,
  Target,
  Clock,
  OfficeBuilding,
  List,
} from '@element-plus/icons-vue';
import { useTrainingStore } from '@/stores/training';
import { getTrainingRounds } from '@/api/training';
import type { TrainingRound, TrainingConfig } from '@/types';
import AccuracyChart from '@/components/AccuracyChart.vue';

const trainingStore = useTrainingStore();

const showStartDialog = ref(false);
const loadingRounds = ref(false);
const roundsData = ref<TrainingRound[]>([]);
const roundsPage = ref(1);
const roundsPageSize = ref(10);
const totalRounds = ref(0);

const trainingConfig = reactive<TrainingConfig>({
  max_rounds: 50,
  target_accuracy: 0.95,
  min_clients: 2,
  epsilon: 0.1,
  learning_rate: 0.001,
});

const statusTextMap: Record<string, string> = {
  pending: '等待中',
  in_progress: '进行中',
  completed: '已完成',
  failed: '失败',
};

const statusText = computed(() => {
  if (trainingStore.isRunning) return '训练进行中';
  if (trainingStore.currentRound > 0) return '已暂停';
  return '未开始';
});

const progressColor = (accuracy: number) => {
  if (accuracy >= 0.9) return '#00B42A';
  if (accuracy >= 0.75) return '#165DFF';
  if (accuracy >= 0.6) return '#FF7D00';
  return '#F53F3F';
};

const statusTagType = (status: string) => {
  const map: Record<string, any> = {
    pending: 'info',
    in_progress: 'warning',
    completed: 'success',
    failed: 'danger',
  };
  return map[status] || 'info';
};

const handleStartTraining = async () => {
  try {
    const result = await trainingStore.startTraining({ ...trainingConfig });
    if (result.success) {
      ElMessage.success(result.message);
      showStartDialog.value = false;
      loadRounds();
    }
  } catch (error) {
    console.error('Start training failed:', error);
  }
};

const handleStopTraining = async () => {
  try {
    await ElMessageBox.confirm(
      '确定要停止当前训练吗？停止后可以重新开始。',
      '确认停止',
      {
        confirmButtonText: '确定停止',
        cancelButtonText: '继续训练',
        type: 'warning',
      }
    );
    const result = await trainingStore.stopTraining();
    if (result.success) {
      ElMessage.success(result.message);
      loadRounds();
    }
  } catch {
    // User cancelled
  }
};

const loadRounds = async () => {
  loadingRounds.value = true;
  try {
    const response = await getTrainingRounds(roundsPage.value, roundsPageSize.value);
    roundsData.value = response.rounds;
    totalRounds.value = response.total;
  } catch (error) {
    console.error('Failed to load rounds:', error);
  } finally {
    loadingRounds.value = false;
  }
};

const formatDate = (dateStr: string) => {
  if (!dateStr) return '-';
  return new Date(dateStr).toLocaleString('zh-CN');
};

onMounted(() => {
  loadRounds();
});
</script>

<style scoped>
.training-page {
  display: flex;
  flex-direction: column;
  gap: 24px;
}

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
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

.status-overview {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 20px;
}

.status-item {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 20px;
  background: linear-gradient(135deg, rgba(30, 35, 50, 0.95) 0%, rgba(20, 25, 40, 0.9) 100%);
  border-radius: 12px;
  border: 1px solid rgba(255, 255, 255, 0.08);
}

.status-item.main-status {
  border: 2px solid rgba(22, 93, 255, 0.3);
  background: linear-gradient(135deg, rgba(22, 93, 255, 0.1) 0%, rgba(20, 25, 40, 0.95) 100%);
}

.status-indicator {
  width: 14px;
  height: 14px;
  border-radius: 50%;
  background: #86909C;
  position: relative;
}

.status-indicator.running {
  background: #00B42A;
  box-shadow: 0 0 12px rgba(0, 180, 42, 0.6);
}

.status-indicator.running::after {
  content: '';
  position: absolute;
  inset: -4px;
  border-radius: 50%;
  background: #00B42A;
  opacity: 0.3;
  animation: pulse 1.5s infinite;
}

@keyframes pulse {
  0%, 100% { opacity: 0.3; transform: scale(1); }
  50% { opacity: 0.6; transform: scale(1.3); }
}

.status-icon {
  width: 40px;
  height: 40px;
  border-radius: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff;
  font-size: 20px;
}

.status-icon.blue {
  background: rgba(22, 93, 255, 0.2);
  color: #165DFF;
}

.status-icon.green {
  background: rgba(0, 180, 42, 0.2);
  color: #00B42A;
}

.status-icon.orange {
  background: rgba(255, 125, 0, 0.2);
  color: #FF7D00;
}

.status-label {
  font-size: 12px;
  color: #86909C;
  margin-bottom: 4px;
}

.status-value {
  font-size: 18px;
  font-weight: 700;
  color: #fff;
}

.status-value.highlight {
  font-size: 24px;
  color: #165DFF;
  font-family: 'SF Mono', monospace;
}

.content-grid {
  display: grid;
  grid-template-columns: 2fr 1fr;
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

.center-list {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.center-row {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 16px;
  background: rgba(0, 0, 0, 0.2);
  border-radius: 10px;
  transition: all 0.2s ease;
}

.center-row:hover {
  background: rgba(22, 93, 255, 0.05);
}

.center-info {
  display: flex;
  align-items: center;
  gap: 12px;
  min-width: 140px;
}

.status-dot {
  width: 10px;
  height: 10px;
  border-radius: 50%;
  flex-shrink: 0;
}

.status-dot.status-online {
  background: #00B42A;
  box-shadow: 0 0 8px rgba(0, 180, 42, 0.6);
}

.status-dot.status-training {
  background: #FF7D00;
  box-shadow: 0 0 8px rgba(255, 125, 0, 0.6);
  animation: blink 1s infinite;
}

.status-dot.status-offline {
  background: #F53F3F;
}

.status-dot.status-idle {
  background: #86909C;
}

@keyframes blink {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.4; }
}

.center-name {
  font-size: 14px;
  font-weight: 600;
  color: #fff;
  margin-bottom: 2px;
}

.center-id {
  font-size: 11px;
  color: #4E5969;
}

.center-progress {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.accuracy-display {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
}

.accuracy-value {
  font-size: 16px;
  font-weight: 700;
  color: #fff;
  font-family: 'SF Mono', monospace;
}

.accuracy-label {
  font-size: 11px;
  color: #4E5969;
}

.center-contributions {
  display: flex;
  flex-direction: column;
  align-items: center;
  min-width: 60px;
}

.contribution-count {
  font-size: 20px;
  font-weight: 700;
  color: #165DFF;
  font-family: 'SF Mono', monospace;
}

.contribution-label {
  font-size: 11px;
  color: #4E5969;
}

.rounds-section {
  display: flex;
  flex-direction: column;
}

.highlight {
  color: #165DFF;
  font-weight: 600;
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

.config-form {
  margin-top: 10px;
}

.slider-value {
  text-align: center;
  font-size: 18px;
  font-weight: 700;
  color: #165DFF;
  margin-top: 4px;
}

.form-tip {
  font-size: 12px;
  color: #86909C;
  margin-top: 4px;
}

:deep(.el-dialog) {
  --el-dialog-bg-color: rgba(30, 35, 50, 0.98);
  --el-dialog-border-color: rgba(255, 255, 255, 0.1);
}

:deep(.el-dialog__title) {
  color: #fff;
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
  .status-overview {
    grid-template-columns: repeat(2, 1fr);
  }
  .content-grid {
    grid-template-columns: 1fr;
  }
}
</style>
