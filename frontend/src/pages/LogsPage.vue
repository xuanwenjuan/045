<template>
  <div class="logs-page">
    <div class="page-header">
      <div>
        <h1 class="page-title">日志检索</h1>
        <p class="page-subtitle">检索和查看系统训练日志与聚合记录</p>
      </div>
    </div>

    <div class="stats-cards">
      <div class="stat-item" v-for="(count, level) in logStats.by_level" :key="level">
        <div class="level-icon" :class="`level-${level}`">
          <component :is="levelIcon(level as string)" />
        </div>
        <div>
          <div class="stat-count">{{ count.toLocaleString() }}</div>
          <div class="stat-label">{{ levelText(level as string) }}</div>
        </div>
      </div>
      <div class="stat-item">
        <div class="level-icon level-total">
          <el-icon><Document /></el-icon>
        </div>
        <div>
          <div class="stat-count">{{ logStats.total_logs.toLocaleString() }}</div>
          <div class="stat-label">总日志数</div>
        </div>
      </div>
    </div>

    <div class="section-card">
      <div class="card-header">
        <div class="card-title">
          <el-icon :size="18"><Search /></el-icon>
          <span>日志筛选</span>
        </div>
        <el-button type="primary" :icon="Refresh" @click="loadLogs">
          刷新
        </el-button>
      </div>

      <el-form :model="queryParams" inline class="filter-form">
        <el-form-item label="日志级别">
          <el-select v-model="queryParams.level" placeholder="全部级别" clearable style="width: 140px;">
            <el-option label="INFO" value="info" />
            <el-option label="WARNING" value="warning" />
            <el-option label="ERROR" value="error" />
            <el-option label="DEBUG" value="debug" />
          </el-select>
        </el-form-item>

        <el-form-item label="来源">
          <el-select v-model="queryParams.source" placeholder="全部来源" clearable style="width: 160px;">
            <el-option label="聚合服务器" value="aggregator" />
            <el-option label="中心A" value="center-a" />
            <el-option label="中心B" value="center-b" />
            <el-option label="中心C" value="center-c" />
          </el-select>
        </el-form-item>

        <el-form-item label="中心">
          <el-select v-model="queryParams.center_id" placeholder="全部中心" clearable style="width: 140px;">
            <el-option label="中心A" value="center-a" />
            <el-option label="中心B" value="center-b" />
            <el-option label="中心C" value="center-c" />
          </el-select>
        </el-form-item>

        <el-form-item label="训练轮次">
          <el-input-number
            v-model="queryParams.round_number"
            :min="1"
            placeholder="轮次"
            clearable
            style="width: 120px;"
          />
        </el-form-item>

        <el-form-item label="关键词">
          <el-input
            v-model="queryParams.keyword"
            placeholder="搜索关键词"
            clearable
            style="width: 200px;"
            @keyup.enter="loadLogs"
          />
        </el-form-item>

        <el-form-item>
          <el-button type="primary" @click="loadLogs">
            <el-icon><Search /></el-icon>
            查询
          </el-button>
          <el-button @click="resetFilters">
            <el-icon><RefreshLeft /></el-icon>
            重置
          </el-button>
        </el-form-item>
      </el-form>
    </div>

    <div class="section-card">
      <div class="card-header">
        <div class="card-title">
          <el-icon :size="18"><List /></el-icon>
          <span>日志列表</span>
          <span class="total-badge">共 {{ totalLogs }} 条</span>
        </div>
        <el-button :icon="Download" size="small">
          导出
        </el-button>
      </div>

      <div class="logs-container">
        <el-table
          :data="logsData"
          v-loading="loadingLogs"
          stripe
          size="small"
        >
          <el-table-column label="时间" width="180">
            <template #default="{ row }">
              <span class="timestamp">{{ formatDate(row.timestamp) }}</span>
            </template>
          </el-table-column>
          <el-table-column label="级别" width="100">
            <template #default="{ row }">
              <el-tag :type="levelTagType(row.level)" effect="dark" size="small">
                {{ row.level.toUpperCase() }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column label="来源" width="120">
            <template #default="{ row }">
              <span class="source-tag">{{ row.source }}</span>
            </template>
          </el-table-column>
          <el-table-column label="中心" width="100">
            <template #default="{ row }">
              <span v-if="row.center_id" class="center-tag">{{ row.center_id }}</span>
              <span v-else>-</span>
            </template>
          </el-table-column>
          <el-table-column label="轮次" width="80">
            <template #default="{ row }">
              {{ row.round_number ? `R${row.round_number}` : '-' }}
            </template>
          </el-table-column>
          <el-table-column label="消息" min-width="300">
            <template #default="{ row }">
              <div class="log-message">{{ row.message }}</div>
            </template>
          </el-table-column>
        </el-table>
      </div>

      <div class="pagination-wrapper">
        <el-pagination
          v-model:current-page="queryParams.page"
          v-model:page-size="queryParams.page_size"
          :total="totalLogs"
          :page-sizes="[20, 50, 100, 200]"
          layout="total, sizes, prev, pager, next, jumper"
          @size-change="loadLogs"
          @current-change="loadLogs"
        />
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { reactive, ref, onMounted } from 'vue';
import {
  Search,
  Refresh,
  RefreshLeft,
  Download,
  List,
  Document,
  InfoFilled,
  WarningFilled,
  CircleCloseFilled,
  BugFilled,
} from '@element-plus/icons-vue';
import { searchLogs, getLogStats, type LogQueryParams } from '@/api/logs';
import type { LogEntry } from '@/types';

const loadingLogs = ref(false);
const logsData = ref<LogEntry[]>([]);
const totalLogs = ref(0);

const queryParams = reactive<LogQueryParams>({
  page: 1,
  page_size: 50,
  level: undefined,
  source: undefined,
  center_id: undefined,
  round_number: undefined,
  keyword: undefined,
});

const logStats = ref({
  total_logs: 0,
  by_level: {} as Record<string, number>,
  by_source: {} as Record<string, number>,
  by_center: {} as Record<string, number>,
});

const levelIcon = (level: string) => {
  const map: Record<string, any> = {
    info: InfoFilled,
    warning: WarningFilled,
    error: CircleCloseFilled,
    debug: BugFilled,
  };
  return map[level] || InfoFilled;
};

const levelText = (level: string) => {
  const map: Record<string, string> = {
    info: 'INFO',
    warning: 'WARNING',
    error: 'ERROR',
    debug: 'DEBUG',
  };
  return map[level] || level.toUpperCase();
};

const levelTagType = (level: string) => {
  const map: Record<string, any> = {
    info: 'info',
    warning: 'warning',
    error: 'danger',
    debug: 'success',
  };
  return map[level] || 'info';
};

const loadLogs = async () => {
  loadingLogs.value = true;
  try {
    const params = { ...queryParams };
    Object.keys(params).forEach((key) => {
      const k = key as keyof LogQueryParams;
      if (params[k] === undefined || params[k] === '') {
        delete params[k];
      }
    });

    const response = await searchLogs(params);
    logsData.value = response.logs;
    totalLogs.value = response.total;
  } catch (error) {
    console.error('Failed to load logs:', error);
  } finally {
    loadingLogs.value = false;
  }
};

const loadStats = async () => {
  try {
    logStats.value = await getLogStats();
  } catch (error) {
    console.error('Failed to load log stats:', error);
  }
};

const resetFilters = () => {
  queryParams.page = 1;
  queryParams.page_size = 50;
  queryParams.level = undefined;
  queryParams.source = undefined;
  queryParams.center_id = undefined;
  queryParams.round_number = undefined;
  queryParams.keyword = undefined;
  loadLogs();
};

const formatDate = (dateStr: string) => {
  return new Date(dateStr).toLocaleString('zh-CN', {
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
  });
};

onMounted(() => {
  loadLogs();
  loadStats();
});
</script>

<style scoped>
.logs-page {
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

.stats-cards {
  display: grid;
  grid-template-columns: repeat(5, 1fr);
  gap: 20px;
}

.stat-item {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 20px;
  background: linear-gradient(135deg, rgba(30, 35, 50, 0.95) 0%, rgba(20, 25, 40, 0.9) 100%);
  border-radius: 12px;
  border: 1px solid rgba(255, 255, 255, 0.08);
}

.level-icon {
  width: 48px;
  height: 48px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 24px;
  color: #fff;
}

.level-icon.level-info {
  background: rgba(22, 93, 255, 0.2);
  color: #165DFF;
}

.level-icon.level-warning {
  background: rgba(255, 125, 0, 0.2);
  color: #FF7D00;
}

.level-icon.level-error {
  background: rgba(245, 63, 63, 0.2);
  color: #F53F3F;
}

.level-icon.level-debug {
  background: rgba(0, 180, 42, 0.2);
  color: #00B42A;
}

.level-icon.level-total {
  background: rgba(114, 46, 209, 0.2);
  color: #722ED1;
}

.stat-count {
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

.total-badge {
  font-size: 13px;
  color: #86909C;
  font-weight: 400;
  margin-left: 8px;
}

.filter-form {
  margin-bottom: 0;
}

.filter-form :deep(.el-form-item) {
  margin-bottom: 16px;
}

.logs-container {
  max-height: 600px;
  overflow-y: auto;
}

.timestamp {
  font-family: 'SF Mono', monospace;
  font-size: 12px;
  color: #86909C;
}

.source-tag {
  font-family: 'SF Mono', monospace;
  font-size: 12px;
  padding: 2px 8px;
  background: rgba(22, 93, 255, 0.15);
  color: #165DFF;
  border-radius: 4px;
}

.center-tag {
  font-family: 'SF Mono', monospace;
  font-size: 12px;
  padding: 2px 8px;
  background: rgba(0, 180, 42, 0.15);
  color: #00B42A;
  border-radius: 4px;
}

.log-message {
  font-family: 'SF Mono', monospace;
  font-size: 13px;
  color: #e0e0e0;
  line-height: 1.5;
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

@media (max-width: 1400px) {
  .stats-cards {
    grid-template-columns: repeat(3, 1fr);
  }
}

@media (max-width: 900px) {
  .stats-cards {
    grid-template-columns: repeat(2, 1fr);
  }
}
</style>
