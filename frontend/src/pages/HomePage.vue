<template>
  <div class="dashboard-page">
    <div class="page-header">
      <div>
        <h1 class="page-title">仪表盘</h1>
        <p class="page-subtitle">实时监控联邦学习训练状态与模型性能</p>
      </div>
      <div class="header-actions">
        <el-tag v-if="trainingStore.isRunning" type="warning" effect="dark" size="large">
          <span class="running-dot"></span>
          训练进行中 · 第 {{ trainingStore.currentRound }} 轮
        </el-tag>
        <el-tag v-else type="info" effect="dark" size="large">
          训练已停止
        </el-tag>
      </div>
    </div>

    <div class="stats-grid">
      <StatCard
        title="全局模型准确率"
        :value="trainingStore.currentModel?.accuracy || 0"
        icon="Target"
        color="blue"
        :is-percent="true"
        subtext="最新模型版本"
      />
      <StatCard
        title="参与中心数"
        :value="`${trainingStore.centerStatuses.filter(c => c.status !== 'offline').length}/${trainingStore.centerStatuses.length}`"
        icon="Users"
        color="green"
        subtext="在线/总数"
      />
      <StatCard
        title="当前训练轮次"
        :value="trainingStore.currentRound || 0"
        icon="Cpu"
        color="orange"
        subtext="训练进度"
      />
      <StatCard
        title="总训练样本"
        :value="totalSamples.toLocaleString()"
        icon="Activity"
        color="purple"
        subtext="各中心数据总量"
      />
    </div>

    <div class="content-grid">
      <div class="chart-section">
        <AccuracyChart :data="trainingStore.accuracyHistory" />
      </div>

      <div class="model-info-card">
        <div class="card-title">
          <el-icon :size="18"><Collection /></el-icon>
          <span>当前模型信息</span>
        </div>
        <div v-if="trainingStore.currentModel" class="model-details">
          <div class="detail-row">
            <span class="label">模型版本</span>
            <span class="value">{{ trainingStore.currentModel.version }}</span>
          </div>
          <div class="detail-row">
            <span class="label">准确率</span>
            <span class="value accuracy">{{ (trainingStore.currentModel.accuracy * 100).toFixed(2) }}%</span>
          </div>
          <div class="detail-row">
            <span class="label">损失值</span>
            <span class="value">{{ trainingStore.currentModel.loss.toFixed(4) }}</span>
          </div>
          <div class="detail-row">
            <span class="label">参与客户端</span>
            <span class="value">{{ trainingStore.currentModel.client_count }} 个中心</span>
          </div>
          <div class="detail-row">
            <span class="label">训练轮次</span>
            <span class="value">第 {{ trainingStore.currentModel.round_number }} 轮</span>
          </div>
          <div class="detail-row">
            <span class="label">创建时间</span>
            <span class="value">{{ formatDate(trainingStore.currentModel.created_at) }}</span>
          </div>
        </div>
        <div v-else class="no-model">
          <el-icon :size="48"><Box /></el-icon>
          <p>暂无模型数据</p>
        </div>
      </div>
    </div>

    <div class="centers-section">
      <div class="section-header">
        <h2 class="section-title">
          <el-icon :size="20"><OfficeBuilding /></el-icon>
          参与中心状态
        </h2>
      </div>
      <div class="centers-grid">
        <CenterStatusCard
          v-for="center in trainingStore.centerStatuses"
          :key="center.center_id"
          :center="center"
        />
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue';
import { Collection, Box, OfficeBuilding } from '@element-plus/icons-vue';
import { useTrainingStore } from '@/stores/training';
import StatCard from '@/components/StatCard.vue';
import AccuracyChart from '@/components/AccuracyChart.vue';
import CenterStatusCard from '@/components/CenterStatusCard.vue';

const trainingStore = useTrainingStore();

const totalSamples = computed(() => {
  return trainingStore.centerStatuses.reduce((sum, c) => sum + c.dataset_size, 0);
});

const formatDate = (dateStr: string) => {
  return new Date(dateStr).toLocaleString('zh-CN');
};
</script>

<style scoped>
.dashboard-page {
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

.header-actions {
  display: flex;
  gap: 12px;
  align-items: center;
}

.running-dot {
  display: inline-block;
  width: 8px;
  height: 8px;
  background: #FF7D00;
  border-radius: 50%;
  margin-right: 8px;
  animation: blink 1s infinite;
}

@keyframes blink {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.3; }
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 20px;
}

.content-grid {
  display: grid;
  grid-template-columns: 2fr 1fr;
  gap: 20px;
}

.chart-section {
  min-height: 350px;
}

.model-info-card {
  background: linear-gradient(135deg, rgba(30, 35, 50, 0.95) 0%, rgba(20, 25, 40, 0.9) 100%);
  border-radius: 12px;
  padding: 24px;
  border: 1px solid rgba(255, 255, 255, 0.08);
}

.card-title {
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 16px;
  font-weight: 600;
  color: #fff;
  margin-bottom: 20px;
  padding-bottom: 12px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.06);
}

.model-details {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.detail-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.detail-row .label {
  font-size: 13px;
  color: #86909C;
}

.detail-row .value {
  font-size: 14px;
  font-weight: 600;
  color: #e0e0e0;
  font-family: 'SF Mono', monospace;
}

.detail-row .value.accuracy {
  color: #00B42A;
  font-size: 18px;
}

.no-model {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 40px 20px;
  color: #4E5969;
  gap: 12px;
}

.centers-section {
  background: linear-gradient(135deg, rgba(30, 35, 50, 0.95) 0%, rgba(20, 25, 40, 0.9) 100%);
  border-radius: 12px;
  padding: 24px;
  border: 1px solid rgba(255, 255, 255, 0.08);
}

.section-header {
  margin-bottom: 20px;
}

.section-title {
  display: flex;
  align-items: center;
  gap: 10px;
  margin: 0;
  font-size: 18px;
  font-weight: 600;
  color: #fff;
}

.centers-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 20px;
}

@media (max-width: 1400px) {
  .stats-grid {
    grid-template-columns: repeat(2, 1fr);
  }
  .content-grid {
    grid-template-columns: 1fr;
  }
  .centers-grid {
    grid-template-columns: 1fr;
  }
}
</style>
