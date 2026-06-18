<template>
  <div class="centers-page">
    <div class="page-header">
      <div>
        <h1 class="page-title">中心管理</h1>
        <p class="page-subtitle">管理所有参与联邦训练的医疗机构中心</p>
      </div>
      <el-button type="primary" size="large" :icon="Plus" @click="showRegisterDialog = true">
        注册新中心
      </el-button>
    </div>

    <div class="center-stats-overview">
      <div class="stat-card mini">
        <div class="stat-icon green"><Check /></div>
        <div>
          <div class="stat-value">{{ onlineCount }}</div>
          <div class="stat-label">在线中心</div>
        </div>
      </div>
      <div class="stat-card mini">
        <div class="stat-icon orange"><Clock /></div>
        <div>
          <div class="stat-value">{{ trainingCount }}</div>
          <div class="stat-label">训练中</div>
        </div>
      </div>
      <div class="stat-card mini">
        <div class="stat-icon grey"><Close /></div>
        <div>
          <div class="stat-value">{{ offlineCount }}</div>
          <div class="stat-label">离线</div>
        </div>
      </div>
      <div class="stat-card mini">
        <div class="stat-icon blue"><DataLine /></div>
        <div>
          <div class="stat-value">{{ totalSamples.toLocaleString() }}</div>
          <div class="stat-label">总数据量</div>
        </div>
      </div>
    </div>

    <div class="section-card">
      <div class="card-header">
        <div class="card-title">
          <el-icon :size="18"><OfficeBuilding /></el-icon>
          <span>中心列表</span>
        </div>
        <div class="filter-bar">
          <el-input
            v-model="searchKeyword"
            placeholder="搜索中心名称或ID"
            :prefix-icon="Search"
            clearable
            style="width: 240px; margin-right: 12px;"
          />
          <el-select v-model="statusFilter" placeholder="状态筛选" clearable style="width: 140px;">
            <el-option label="在线" value="online" />
            <el-option label="训练中" value="training" />
            <el-option label="空闲" value="idle" />
            <el-option label="离线" value="offline" />
          </el-select>
        </div>
      </div>

      <el-table :data="filteredCenters" v-loading="loadingCenters" stripe>
        <el-table-column label="中心信息" min-width="200">
          <template #default="{ row }">
            <div class="center-info-cell">
              <div class="status-dot" :class="`status-${row.status.toLowerCase()}`"></div>
              <div>
                <div class="center-name">{{ row.name }}</div>
                <div class="center-id">{{ row.id }}</div>
              </div>
            </div>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="120">
          <template #default="{ row }">
            <el-tag :type="statusTagType(row.status)" effect="dark" size="small">
              {{ statusText(row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="数据集大小" width="120">
          <template #default="{ row }">
            {{ row.dataset_size?.toLocaleString() || '-' }}
          </template>
        </el-table-column>
        <el-table-column label="当前轮次" width="120">
          <template #default="{ row }">
            {{ row.current_round > 0 ? `R${row.current_round}` : '-' }}
          </template>
        </el-table-column>
        <el-table-column label="IP地址" width="160">
          <template #default="{ row }">
            <span class="mono-text">{{ row.ip_address }}</span>
          </template>
        </el-table-column>
        <el-table-column label="最后心跳" width="180">
          <template #default="{ row }">
            {{ formatDate(row.last_heartbeat) }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="160">
          <template #default="{ row }">
            <el-button-group>
              <el-button type="primary" link size="small" @click="viewCenterDetail(row)">
                详情
              </el-button>
              <el-button type="danger" link size="small">
                移除
              </el-button>
            </el-button-group>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <el-dialog
      v-model="showRegisterDialog"
      title="注册新中心"
      width="500px"
      :close-on-click-modal="false"
    >
      <el-form :model="registerForm" label-width="100px" class="register-form">
        <el-form-item label="中心ID" required>
          <el-input v-model="registerForm.center_id" placeholder="例如: center-d" size="large" />
        </el-form-item>
        <el-form-item label="中心名称" required>
          <el-input v-model="registerForm.name" placeholder="例如: 华西医院" size="large" />
        </el-form-item>
        <el-form-item label="API密钥" required>
          <el-input v-model="registerForm.api_key" placeholder="请输入API密钥" size="large" show-password />
        </el-form-item>
        <el-form-item label="IP地址" required>
          <el-input v-model="registerForm.ip_address" placeholder="例如: 192.168.1.100" size="large" />
        </el-form-item>
      </el-form>

      <template #footer>
        <el-button @click="showRegisterDialog = false" size="large">取消</el-button>
        <el-button type="primary" size="large" @click="handleRegister">
          注册
        </el-button>
      </template>
    </el-dialog>

    <el-drawer
      v-model="showDetailDrawer"
      title="中心详情"
      size="600px"
      direction="rtl"
    >
      <div v-if="selectedCenter" class="detail-content">
        <div class="detail-section">
          <h3 class="section-title">基本信息</h3>
          <div class="detail-grid">
            <div class="detail-item">
              <span class="label">中心ID</span>
              <span class="value mono-text">{{ selectedCenter.id }}</span>
            </div>
            <div class="detail-item">
              <span class="label">中心名称</span>
              <span class="value">{{ selectedCenter.name }}</span>
            </div>
            <div class="detail-item">
              <span class="label">状态</span>
              <el-tag :type="statusTagType(selectedCenter.status)" effect="dark" size="small">
                {{ statusText(selectedCenter.status) }}
              </el-tag>
            </div>
            <div class="detail-item">
              <span class="label">IP地址</span>
              <span class="value mono-text">{{ selectedCenter.ip_address }}</span>
            </div>
            <div class="detail-item">
              <span class="label">数据集大小</span>
              <span class="value">{{ selectedCenter.dataset_size?.toLocaleString() }}</span>
            </div>
            <div class="detail-item">
              <span class="label">当前轮次</span>
              <span class="value">R{{ selectedCenter.current_round }}</span>
            </div>
          </div>
        </div>

        <div class="detail-section">
          <h3 class="section-title">梯度上传历史</h3>
          <el-table :data="centerGradients" v-loading="loadingGradients" size="small">
            <el-table-column label="轮次" width="100">
              <template #default="{ row }">R{{ row.round_number }}</template>
            </el-table-column>
            <el-table-column label="样本数" width="100">
              <template #default="{ row }">{{ row.sample_count }}</template>
            </el-table-column>
            <el-table-column label="文件大小" width="100">
              <template #default="{ row }">{{ formatSize(row.file_size) }}</template>
            </el-table-column>
            <el-table-column label="加密">
              <template #default="{ row }">
                <el-tag :type="row.is_encrypted ? 'success' : 'info'" size="small">
                  {{ row.is_encrypted ? '已加密' : '未加密' }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column label="DP参数" width="80">
              <template #default="{ row }">
                ε={{ row.dp_epsilon }}
              </template>
            </el-table-column>
            <el-table-column label="上传时间" width="160">
              <template #default="{ row }">{{ formatDate(row.uploaded_at) }}</template>
            </el-table-column>
          </el-table>
        </div>
      </div>
    </el-drawer>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue';
import { ElMessage } from 'element-plus';
import {
  Plus,
  Search,
  Check,
  Close,
  Clock,
  DataLine,
  OfficeBuilding,
} from '@element-plus/icons-vue';
import { useTrainingStore } from '@/stores/training';
import { getAllCenters, getCenterGradients, registerCenter } from '@/api/centers';
import type { Center, GradientUpload } from '@/types';

const trainingStore = useTrainingStore();

const loadingCenters = ref(false);
const loadingGradients = ref(false);
const centersData = ref<Center[]>([]);
const searchKeyword = ref('');
const statusFilter = ref('');
const showRegisterDialog = ref(false);
const showDetailDrawer = ref(false);
const selectedCenter = ref<Center | null>(null);
const centerGradients = ref<GradientUpload[]>([]);

const registerForm = ref({
  center_id: '',
  name: '',
  api_key: '',
  ip_address: '',
});

const filteredCenters = computed(() => {
  let result = [...centersData.value];

  if (searchKeyword.value) {
    const keyword = searchKeyword.value.toLowerCase();
    result = result.filter(
      (c) => c.name.toLowerCase().includes(keyword) || c.id.toLowerCase().includes(keyword)
    );
  }

  if (statusFilter.value) {
    result = result.filter((c) => c.status.toLowerCase() === statusFilter.value);
  }

  return result;
});

const onlineCount = computed(() =>
  centersData.value.filter((c) => c.status === 'online').length
);

const trainingCount = computed(() =>
  centersData.value.filter((c) => c.status === 'training').length
);

const offlineCount = computed(() =>
  centersData.value.filter((c) => c.status === 'offline').length
);

const totalSamples = computed(() =>
  centersData.value.reduce((sum, c) => sum + (c.dataset_size || 0), 0)
);

const statusTagType = (status: string) => {
  const map: Record<string, any> = {
    online: 'success',
    training: 'warning',
    idle: 'info',
    offline: 'danger',
  };
  return map[status.toLowerCase()] || 'info';
};

const statusText = (status: string) => {
  const map: Record<string, string> = {
    online: '在线',
    training: '训练中',
    idle: '空闲',
    offline: '离线',
  };
  return map[status.toLowerCase()] || status;
};

const loadCenters = async () => {
  loadingCenters.value = true;
  try {
    centersData.value = await getAllCenters();
  } catch (error) {
    console.error('Failed to load centers:', error);
  } finally {
    loadingCenters.value = false;
  }
};

const viewCenterDetail = async (center: Center) => {
  selectedCenter.value = center;
  showDetailDrawer.value = true;
  loadingGradients.value = true;
  try {
    centerGradients.value = await getCenterGradients(center.id);
  } catch (error) {
    console.error('Failed to load center gradients:', error);
  } finally {
    loadingGradients.value = false;
  }
};

const handleRegister = async () => {
  try {
    await registerCenter(registerForm.value);
    ElMessage.success('中心注册成功');
    showRegisterDialog.value = false;
    loadCenters();
    registerForm.value = { center_id: '', name: '', api_key: '', ip_address: '' };
  } catch (error) {
    console.error('Registration failed:', error);
  }
};

const formatDate = (dateStr: string) => {
  if (!dateStr) return '-';
  return new Date(dateStr).toLocaleString('zh-CN');
};

const formatSize = (bytes: number) => {
  if (!bytes) return '-';
  if (bytes < 1024) return bytes + ' B';
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB';
  return (bytes / (1024 * 1024)).toFixed(1) + ' MB';
};

onMounted(() => {
  loadCenters();
});
</script>

<style scoped>
.centers-page {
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

.center-stats-overview {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 20px;
}

.stat-card.mini {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 20px;
  background: linear-gradient(135deg, rgba(30, 35, 50, 0.95) 0%, rgba(20, 25, 40, 0.9) 100%);
  border-radius: 12px;
  border: 1px solid rgba(255, 255, 255, 0.08);
}

.stat-icon {
  width: 48px;
  height: 48px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 24px;
  color: #fff;
}

.stat-icon.green {
  background: rgba(0, 180, 42, 0.2);
  color: #00B42A;
}

.stat-icon.orange {
  background: rgba(255, 125, 0, 0.2);
  color: #FF7D00;
}

.stat-icon.grey {
  background: rgba(134, 144, 156, 0.2);
  color: #86909C;
}

.stat-icon.blue {
  background: rgba(22, 93, 255, 0.2);
  color: #165DFF;
}

.stat-value {
  font-size: 24px;
  font-weight: 700;
  color: #fff;
  font-family: 'SF Mono', monospace;
}

.stat-label {
  font-size: 12px;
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

.filter-bar {
  display: flex;
  align-items: center;
}

.center-info-cell {
  display: flex;
  align-items: center;
  gap: 12px;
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

.mono-text {
  font-family: 'SF Mono', monospace;
}

.detail-content {
  display: flex;
  flex-direction: column;
  gap: 24px;
}

.detail-section {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.section-title {
  margin: 0;
  font-size: 16px;
  font-weight: 600;
  color: #fff;
  padding-bottom: 8px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.06);
}

.detail-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16px;
}

.detail-item {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.detail-item .label {
  font-size: 12px;
  color: #86909C;
}

.detail-item .value {
  font-size: 14px;
  font-weight: 500;
  color: #e0e0e0;
}

.register-form {
  margin-top: 10px;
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

:deep(.el-drawer) {
  --el-drawer-bg-color: rgba(20, 25, 36, 0.98);
}

:deep(.el-drawer__header) {
  color: #fff;
  border-bottom: 1px solid rgba(255, 255, 255, 0.06);
}

:deep(.el-dialog) {
  --el-dialog-bg-color: rgba(30, 35, 50, 0.98);
  --el-dialog-border-color: rgba(255, 255, 255, 0.1);
}

:deep(.el-dialog__title) {
  color: #fff;
}

@media (max-width: 1200px) {
  .center-stats-overview {
    grid-template-columns: repeat(2, 1fr);
  }
}
</style>
