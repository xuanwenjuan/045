<template>
  <div class="center-card" :class="statusClass">
    <div class="card-header">
      <div class="center-info">
        <div class="status-indicator" :class="statusClass"></div>
        <div>
          <h3 class="center-name">{{ center.center_name }}</h3>
          <span class="center-id">{{ center.center_id }}</span>
        </div>
      </div>
      <el-tag :type="statusTagType" size="small" effect="dark">
        {{ statusText }}
      </el-tag>
    </div>

    <div class="card-stats">
      <div class="stat-item">
        <span class="stat-label">本地准确率</span>
        <span class="stat-value accuracy">{{ (center.local_accuracy * 100).toFixed(1) }}%</span>
      </div>
      <div class="stat-item">
        <span class="stat-label">贡献轮次</span>
        <span class="stat-value">{{ center.contributions }}</span>
      </div>
      <div class="stat-item">
        <span class="stat-label">数据集大小</span>
        <span class="stat-value">{{ center.dataset_size }}</span>
      </div>
    </div>

    <div class="card-footer">
      <span class="last-contribution">
        上次贡献: {{ formatTime(center.last_contribution) }}
      </span>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue';
import type { CenterStatus } from '@/types';

const props = defineProps<{
  center: CenterStatus;
}>();

const statusClass = computed(() => {
  const status = props.center.status.toLowerCase();
  if (status === 'online') return 'status-online';
  if (status === 'training') return 'status-training';
  if (status === 'offline') return 'status-offline';
  return 'status-idle';
});

const statusTagType = computed(() => {
  const status = props.center.status.toLowerCase();
  if (status === 'online') return 'success';
  if (status === 'training') return 'warning';
  if (status === 'offline') return 'danger';
  return 'info';
});

const statusText = computed(() => {
  const statusMap: Record<string, string> = {
    online: '在线',
    training: '训练中',
    offline: '离线',
    idle: '空闲',
  };
  return statusMap[props.center.status.toLowerCase()] || props.center.status;
});

const formatTime = (timeStr: string) => {
  if (!timeStr) return '暂无';
  const date = new Date(timeStr);
  const now = new Date();
  const diff = now.getTime() - date.getTime();
  const minutes = Math.floor(diff / 60000);
  const hours = Math.floor(diff / 3600000);

  if (minutes < 1) return '刚刚';
  if (minutes < 60) return `${minutes}分钟前`;
  if (hours < 24) return `${hours}小时前`;
  return date.toLocaleDateString('zh-CN');
};
</script>

<style scoped>
.center-card {
  background: linear-gradient(135deg, rgba(30, 35, 50, 0.95) 0%, rgba(20, 25, 40, 0.9) 100%);
  border-radius: 12px;
  padding: 20px;
  border: 1px solid rgba(255, 255, 255, 0.08);
  transition: all 0.3s ease;
  position: relative;
  overflow: hidden;
}

.center-card::before {
  content: '';
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  height: 3px;
  background: #444;
  transition: background 0.3s ease;
}

.center-card.status-online::before {
  background: linear-gradient(90deg, #00B42A, #0fc6c2);
}

.center-card.status-training::before {
  background: linear-gradient(90deg, #FF7D00, #FFC300);
}

.center-card.status-offline::before {
  background: linear-gradient(90deg, #F53F3F, #FF7D00);
}

.center-card.status-idle::before {
  background: linear-gradient(90deg, #86909C, #4E5969);
}

.center-card:hover {
  transform: translateY(-2px);
  box-shadow: 0 8px 32px rgba(0, 0, 0, 0.3);
  border-color: rgba(22, 93, 255, 0.3);
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 16px;
}

.center-info {
  display: flex;
  align-items: center;
  gap: 12px;
}

.status-indicator {
  width: 12px;
  height: 12px;
  border-radius: 50%;
  position: relative;
}

.status-indicator::after {
  content: '';
  position: absolute;
  top: -4px;
  left: -4px;
  right: -4px;
  bottom: -4px;
  border-radius: 50%;
  opacity: 0.3;
}

.status-indicator.status-online {
  background: #00B42A;
  box-shadow: 0 0 12px rgba(0, 180, 42, 0.6);
}

.status-indicator.status-online::after {
  background: #00B42A;
  animation: pulse 2s infinite;
}

.status-indicator.status-training {
  background: #FF7D00;
  box-shadow: 0 0 12px rgba(255, 125, 0, 0.6);
}

.status-indicator.status-training::after {
  background: #FF7D00;
  animation: pulse 1.5s infinite;
}

.status-indicator.status-offline {
  background: #F53F3F;
}

.status-indicator.status-idle {
  background: #86909C;
}

@keyframes pulse {
  0%, 100% { opacity: 0.3; transform: scale(1); }
  50% { opacity: 0.6; transform: scale(1.2); }
}

.center-name {
  font-size: 16px;
  font-weight: 600;
  color: #fff;
  margin: 0 0 2px 0;
}

.center-id {
  font-size: 12px;
  color: #86909C;
}

.card-stats {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 12px;
  margin-bottom: 16px;
  padding: 16px 0;
  border-top: 1px solid rgba(255, 255, 255, 0.06);
  border-bottom: 1px solid rgba(255, 255, 255, 0.06);
}

.stat-item {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.stat-label {
  font-size: 11px;
  color: #86909C;
  text-transform: uppercase;
  letter-spacing: 0.5px;
}

.stat-value {
  font-size: 20px;
  font-weight: 700;
  color: #e0e0e0;
  font-family: 'SF Mono', monospace;
}

.stat-value.accuracy {
  color: #165DFF;
}

.card-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.last-contribution {
  font-size: 12px;
  color: #86909C;
}
</style>
