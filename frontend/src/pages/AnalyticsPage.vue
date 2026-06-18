<template>
  <div class="analytics-page">
    <div class="page-header">
      <div>
        <h1 class="page-title">模型质量分析</h1>
        <p class="page-subtitle">梯度质量评估、数据分布漂移检测、模型收敛分析与垂直联邦学习</p>
      </div>
      <div class="header-actions">
        <el-button type="primary" :icon="Refresh" @click="refreshAll" :loading="refreshing">
          刷新数据
        </el-button>
      </div>
    </div>

    <div class="summary-cards">
      <div class="summary-card">
        <div class="card-icon blue"><Warning /></div>
        <div class="card-info">
          <div class="card-value">{{ qualityData?.accepted_clients ?? '-' }}</div>
          <div class="card-label">合格梯度</div>
        </div>
      </div>
      <div class="summary-card">
        <div class="card-icon red"><Warning /></div>
        <div class="card-info">
          <div class="card-value">{{ qualityData?.rejected_clients ?? '-' }}</div>
          <div class="card-label">剔除梯度</div>
        </div>
      </div>
      <div class="summary-card">
        <div class="card-icon orange"><TrendCharts /></div>
        <div class="card-info">
          <div class="card-value">{{ convergenceData?.convergence?.is_converged ? '已收敛' : '训练中' }}</div>
          <div class="card-label">收敛状态</div>
        </div>
      </div>
      <div class="summary-card">
        <div class="card-icon green"><Connection /></div>
        <div class="card-info">
          <div class="card-value">{{ splitnnData?.active_parties?.length ?? '-' }}</div>
          <div class="card-label">垂直联邦参与方</div>
        </div>
      </div>
    </div>

    <div class="charts-row">
      <div class="chart-card wide">
        <div class="chart-header">
          <h3>全局模型收敛曲线</h3>
          <el-tag v-if="convergenceData?.convergence?.is_converged" type="success" effect="dark" size="small">已收敛</el-tag>
          <el-tag v-else type="warning" effect="dark" size="small">训练中</el-tag>
        </div>
        <div class="chart-wrapper" ref="convergenceChartRef"></div>
      </div>

      <div class="chart-card">
        <div class="chart-header">
          <h3>数据分布漂移 (Wasserstein)</h3>
        </div>
        <div class="chart-wrapper" ref="driftChartRef"></div>
      </div>
    </div>

    <div class="charts-row">
      <div class="chart-card">
        <div class="chart-header">
          <h3>梯度质量评估</h3>
        </div>
        <div class="chart-wrapper" ref="qualityChartRef"></div>
      </div>

      <div class="chart-card">
        <div class="chart-header">
          <h3>梯度范数分布</h3>
        </div>
        <div class="chart-wrapper" ref="normChartRef"></div>
      </div>
    </div>

    <div class="section-row">
      <div class="section-card">
        <div class="section-header">
          <h3><el-icon><Warning /></el-icon> 梯度质量详情</h3>
        </div>
        <div class="quality-table-wrapper">
          <el-table :data="qualityData?.per_client || []" stripe v-if="qualityData?.has_data" max-height="360">
            <el-table-column prop="client_id" label="中心" width="120">
              <template #default="{ row }">
                <span class="center-name-cell">{{ centerNameMap[row.client_id] || row.client_id }}</span>
              </template>
            </el-table-column>
            <el-table-column label="梯度范数" width="120">
              <template #default="{ row }">{{ row.gradient_norm.toFixed(4) }}</template>
            </el-table-column>
            <el-table-column label="Z-Score" width="100">
              <template #default="{ row }">
                <span :class="{ 'danger-text': Math.abs(row.z_score) > 2.5 }">{{ row.z_score.toFixed(3) }}</span>
              </template>
            </el-table-column>
            <el-table-column label="余弦相似度" width="120">
              <template #default="{ row }">
                <span :class="{ 'danger-text': row.cosine_similarity < -0.3 }">{{ row.cosine_similarity.toFixed(4) }}</span>
              </template>
            </el-table-column>
            <el-table-column label="样本数" width="80">
              <template #default="{ row }">{{ row.sample_count }}</template>
            </el-table-column>
            <el-table-column label="状态" width="100">
              <template #default="{ row }">
                <el-tag :type="row.is_accepted ? 'success' : 'danger'" effect="dark" size="small">
                  {{ row.is_accepted ? '通过' : '剔除' }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column label="剔除原因" min-width="150">
              <template #default="{ row }">
                <span v-if="row.reject_reasons.length === 0" class="muted">-</span>
                <el-tag v-for="reason in row.reject_reasons" :key="reason" type="danger" size="small" style="margin-right: 4px;">
                  {{ reason }}
                </el-tag>
              </template>
            </el-table-column>
          </el-table>
          <div v-else class="no-data">暂无质量评估数据，请先启动训练</div>
        </div>
      </div>

      <div class="section-card">
        <div class="section-header">
          <h3><el-icon><Connection /></el-icon> 垂直联邦学习 (SplitNN)</h3>
        </div>
        <div class="splitnn-content">
          <div class="splitnn-parties">
            <div
              v-for="party in splitnnData?.parties || []"
              :key="party.party_id"
              class="party-card"
              :class="{ active: party.is_active }"
            >
              <div class="party-header">
                <div class="party-icon" :class="partyColorClass(party.party_id)">
                  {{ partyIcon(party.party_id) }}
                </div>
                <div class="party-info">
                  <div class="party-name">{{ partyDisplayName(party.party_id) }}</div>
                  <div class="party-meta">特征维度: {{ party.feature_dim }} · 参数: {{ (party.parameter_count / 1000).toFixed(1) }}K</div>
                </div>
                <el-tag :type="party.is_active ? 'success' : 'info'" effect="dark" size="small">
                  {{ party.is_active ? '活跃' : '未启用' }}
                </el-tag>
              </div>
              <div class="party-feature-desc">
                {{ partyFeatureDesc(party.party_id) }}
              </div>
            </div>
          </div>
          <div class="splitnn-diagram">
            <div class="diagram-title">SplitNN 架构示意</div>
            <div class="diagram-flow">
              <div class="diagram-party" v-for="party in activeParties" :key="party">
                <div class="diagram-box bottom">{{ partyDisplayName(party) }}</div>
                <div class="diagram-arrow">↓ 激活值</div>
              </div>
              <div class="diagram-connector">
                <div class="diagram-box top">顶层网络 (聚合)</div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted, nextTick } from 'vue';
import { Refresh, Warning, TrendCharts, Connection } from '@element-plus/icons-vue';
import * as echarts from 'echarts';
import {
  getQualityAssessment,
  getDriftAnalysis,
  getConvergenceAnalysis,
  getSplitNNStatus,
} from '@/api/analytics';
import type {
  QualityAssessment,
  DriftAnalysis,
  ConvergenceAnalysis,
  SplitNNStatus,
} from '@/types';

const refreshing = ref(false);
const qualityData = ref<QualityAssessment | null>(null);
const driftData = ref<DriftAnalysis | null>(null);
const convergenceData = ref<ConvergenceAnalysis | null>(null);
const splitnnData = ref<SplitNNStatus | null>(null);

const convergenceChartRef = ref<HTMLDivElement>();
const driftChartRef = ref<HTMLDivElement>();
const qualityChartRef = ref<HTMLDivElement>();
const normChartRef = ref<HTMLDivElement>();

let convergenceChart: echarts.ECharts | null = null;
let driftChart: echarts.ECharts | null = null;
let qualityChart: echarts.ECharts | null = null;
let normChart: echarts.ECharts | null = null;

const centerNameMap: Record<string, string> = {
  'center-a': '北京协和医院',
  'center-b': '上海瑞金医院',
  'center-c': '广州中山医院',
};

const activeParties = computed(() => splitnnData.value?.active_parties || []);

const partyDisplayName = (id: string) => {
  const map: Record<string, string> = {
    'ct_images': 'CT影像',
    'serum_markers': '血清标志物',
    'clinical_indicators': '临床指标',
    'top_network': '顶层网络',
  };
  return map[id] || id;
};

const partyIcon = (id: string) => {
  const map: Record<string, string> = { 'ct_images': 'CT', 'serum_markers': 'SE', 'clinical_indicators': 'CL', 'top_network': 'TP' };
  return map[id] || '??';
};

const partyColorClass = (id: string) => {
  const map: Record<string, string> = { 'ct_images': 'blue', 'serum_markers': 'green', 'clinical_indicators': 'orange', 'top_network': 'purple' };
  return map[id] || '';
};

const partyFeatureDesc = (id: string) => {
  const map: Record<string, string> = {
    'ct_images': 'CT肺部影像数据，包含肺结节切片，使用CNN提取视觉特征',
    'serum_markers': '血清学标志物（CEA、NSE、CYFRA21-1等），使用MLP提取特征',
    'clinical_indicators': '临床指标（年龄、吸烟史、家族史等），使用MLP提取特征',
    'top_network': '聚合各参与方底层特征，进行联合预测分类',
  };
  return map[id] || '';
};

const initCharts = async () => {
  await nextTick();
  if (convergenceChartRef.value) {
    convergenceChart = echarts.init(convergenceChartRef.value, 'dark');
  }
  if (driftChartRef.value) {
    driftChart = echarts.init(driftChartRef.value, 'dark');
  }
  if (qualityChartRef.value) {
    qualityChart = echarts.init(qualityChartRef.value, 'dark');
  }
  if (normChartRef.value) {
    normChart = echarts.init(normChartRef.value, 'dark');
  }
  window.addEventListener('resize', handleResize);
};

const handleResize = () => {
  convergenceChart?.resize();
  driftChart?.resize();
  qualityChart?.resize();
  normChart?.resize();
};

const renderConvergenceChart = () => {
  if (!convergenceChart || !convergenceData.value) return;
  const data = convergenceData.value;
  const rounds = data.accuracy_history.map((_, i) => i + 1);

  const option: echarts.EChartsOption = {
    tooltip: {
      trigger: 'axis',
      backgroundColor: 'rgba(30, 30, 50, 0.95)',
      borderColor: '#165DFF',
      textStyle: { color: '#fff' },
    },
    legend: {
      data: ['准确率', '损失值'],
      textStyle: { color: '#aaa' },
      top: 5,
    },
    grid: { left: 60, right: 60, top: 50, bottom: 40 },
    xAxis: {
      type: 'category',
      data: rounds,
      name: '训练轮次',
      nameTextStyle: { color: '#888' },
      axisLine: { lineStyle: { color: '#444' } },
      axisLabel: { color: '#aaa' },
    },
    yAxis: [
      {
        type: 'value',
        name: '准确率',
        min: 0.5,
        max: 1,
        nameTextStyle: { color: '#888' },
        axisLine: { lineStyle: { color: '#165DFF' } },
        axisLabel: { color: '#aaa', formatter: (v: number) => `${(v * 100).toFixed(0)}%` },
        splitLine: { lineStyle: { color: 'rgba(255,255,255,0.05)' } },
      },
      {
        type: 'value',
        name: '损失值',
        nameTextStyle: { color: '#888' },
        axisLine: { lineStyle: { color: '#FF7D00' } },
        axisLabel: { color: '#aaa' },
        splitLine: { show: false },
      },
    ],
    series: [
      {
        name: '准确率',
        type: 'line' as const,
        data: data.accuracy_history,
        smooth: true,
        symbol: 'circle',
        symbolSize: 6,
        lineStyle: { width: 3, color: '#165DFF' },
        itemStyle: { color: '#165DFF' },
        areaStyle: {
          color: { type: 'linear', x: 0, y: 0, x2: 0, y2: 1, colorStops: [
            { offset: 0, color: 'rgba(22,93,255,0.2)' },
            { offset: 1, color: 'rgba(22,93,255,0.02)' },
          ] },
        },
      },
      {
        name: '损失值',
        type: 'line' as const,
        yAxisIndex: 1,
        data: data.loss_history,
        smooth: true,
        symbol: 'diamond',
        symbolSize: 5,
        lineStyle: { width: 2, color: '#FF7D00', type: 'dashed' },
        itemStyle: { color: '#FF7D00' },
      },
    ],
  };
  convergenceChart.setOption(option);
};

const renderDriftChart = () => {
  if (!driftChart || !driftData.value) return;
  const trend = driftData.value.drift_trend;
  if (!trend.length) return;

  const centerIds = [...new Set(trend.map((t) => t.center_id))];
  const rounds = [...new Set(trend.map((t) => t.round_number))].sort((a, b) => a - b);

  const series = centerIds.map((centerId) => {
    const centerData = trend.filter((t) => t.center_id === centerId);
    const dataMap = new Map(centerData.map((d) => [d.round_number, d.wasserstein_distance]));
    return {
      name: centerNameMap[centerId] || centerId,
      type: 'line' as const,
      smooth: true,
      data: rounds.map((r) => dataMap.get(r) ?? null),
      symbol: 'circle',
      symbolSize: 6,
    };
  });

  const option: echarts.EChartsOption = {
    tooltip: {
      trigger: 'axis',
      backgroundColor: 'rgba(30,30,50,0.95)',
      borderColor: '#165DFF',
      textStyle: { color: '#fff' },
      formatter: (params: any) => {
        let tip = `第 ${params[0].name} 轮<br/>`;
        params.forEach((p: any) => {
          const level = p.value < 0.1 ? '正常' : p.value < 0.3 ? '轻微' : p.value < 0.6 ? '中等' : '严重';
          tip += `${p.marker} ${p.seriesName}: <b>${p.value?.toFixed(4)}</b> (${level})<br/>`;
        });
        return tip;
      },
    },
    legend: { textStyle: { color: '#aaa' }, top: 5 },
    grid: { left: 60, right: 30, top: 50, bottom: 40 },
    xAxis: {
      type: 'category',
      data: rounds,
      name: '训练轮次',
      nameTextStyle: { color: '#888' },
      axisLine: { lineStyle: { color: '#444' } },
      axisLabel: { color: '#aaa' },
    },
    yAxis: {
      type: 'value',
      name: 'Wasserstein距离',
      nameTextStyle: { color: '#888' },
      axisLine: { lineStyle: { color: '#444' } },
      axisLabel: { color: '#aaa' },
      splitLine: { lineStyle: { color: 'rgba(255,255,255,0.05)' } },
    },
    visualMap: {
      show: false,
      pieces: [
        { lte: 0.1, color: '#00B42A' },
        { gt: 0.1, lte: 0.3, color: '#165DFF' },
        { gt: 0.3, lte: 0.6, color: '#FF7D00' },
        { gt: 0.6, color: '#F53F3F' },
      ],
    },
    series,
  };
  driftChart.setOption(option);
};

const renderQualityChart = () => {
  if (!qualityChart || !qualityData.value?.has_data) return;
  const data = qualityData.value;
  const clients = data.per_client.map((c) => centerNameMap[c.client_id] || c.client_id);
  const zScores = data.per_client.map((c) => c.z_score);
  const cosSims = data.per_client.map((c) => c.cosine_similarity);
  const accepted = data.per_client.map((c) => c.is_accepted);

  const option: echarts.EChartsOption = {
    tooltip: {
      trigger: 'axis',
      backgroundColor: 'rgba(30,30,50,0.95)',
      borderColor: '#165DFF',
      textStyle: { color: '#fff' },
    },
    legend: { textStyle: { color: '#aaa' }, top: 5, data: ['Z-Score', '余弦相似度'] },
    grid: { left: 60, right: 30, top: 50, bottom: 40 },
    xAxis: {
      type: 'category',
      data: clients,
      axisLine: { lineStyle: { color: '#444' } },
      axisLabel: { color: '#aaa', rotate: 15 },
    },
    yAxis: [
      { type: 'value', name: 'Z-Score', axisLine: { lineStyle: { color: '#165DFF' } }, axisLabel: { color: '#aaa' }, splitLine: { lineStyle: { color: 'rgba(255,255,255,0.05)' } } },
      { type: 'value', name: '余弦相似度', axisLine: { lineStyle: { color: '#00B42A' } }, axisLabel: { color: '#aaa' }, splitLine: { show: false } },
    ],
    series: [
      {
        name: 'Z-Score',
        type: 'bar' as const,
        data: zScores.map((z, i) => ({
          value: z,
          itemStyle: { color: accepted[i] ? '#165DFF' : '#F53F3F' },
        })),
        barWidth: 30,
      },
      {
        name: '余弦相似度',
        type: 'line' as const,
        yAxisIndex: 1,
        data: cosSims,
        smooth: true,
        symbol: 'circle',
        symbolSize: 8,
        lineStyle: { color: '#00B42A', width: 2 },
        itemStyle: { color: '#00B42A' },
      },
    ],
  };
  qualityChart.setOption(option);
};

const renderNormChart = () => {
  if (!normChart || !qualityData.value?.has_data) return;
  const data = qualityData.value;
  const clients = data.per_client.map((c) => centerNameMap[c.client_id] || c.client_id);
  const norms = data.per_client.map((c) => c.gradient_norm);

  const option: echarts.EChartsOption = {
    tooltip: {
      trigger: 'axis',
      backgroundColor: 'rgba(30,30,50,0.95)',
      borderColor: '#165DFF',
      textStyle: { color: '#fff' },
    },
    grid: { left: 60, right: 30, top: 30, bottom: 40 },
    xAxis: {
      type: 'category',
      data: clients,
      axisLine: { lineStyle: { color: '#444' } },
      axisLabel: { color: '#aaa', rotate: 15 },
    },
    yAxis: {
      type: 'value',
      name: '梯度范数',
      axisLine: { lineStyle: { color: '#444' } },
      axisLabel: { color: '#aaa' },
      splitLine: { lineStyle: { color: 'rgba(255,255,255,0.05)' } },
    },
    series: [{
      type: 'bar' as const,
      data: norms.map((n, i) => ({
        value: n,
        itemStyle: {
          color: data.per_client[i].is_accepted
            ? new echarts.graphic.LinearGradient(0, 0, 0, 1, [{ offset: 0, color: '#165DFF' }, { offset: 1, color: '#00B4AA' }])
            : '#F53F3F',
        },
      })),
      barWidth: 40,
    }],
  };
  normChart.setOption(option);
};

const refreshAll = async () => {
  refreshing.value = true;
  try {
    const [q, d, c, s] = await Promise.all([
      getQualityAssessment(),
      getDriftAnalysis(),
      getConvergenceAnalysis(),
      getSplitNNStatus(),
    ]);
    qualityData.value = q;
    driftData.value = d;
    convergenceData.value = c;
    splitnnData.value = s;

    await nextTick();
    renderConvergenceChart();
    renderDriftChart();
    renderQualityChart();
    renderNormChart();
  } catch (error) {
    console.error('Failed to refresh analytics:', error);
  } finally {
    refreshing.value = false;
  }
};

onMounted(async () => {
  await initCharts();
  await refreshAll();
});

onUnmounted(() => {
  convergenceChart?.dispose();
  driftChart?.dispose();
  qualityChart?.dispose();
  normChart?.dispose();
  window.removeEventListener('resize', handleResize);
});
</script>

<style scoped>
.analytics-page {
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

.summary-cards {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 20px;
}

.summary-card {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 20px;
  background: linear-gradient(135deg, rgba(30, 35, 50, 0.95) 0%, rgba(20, 25, 40, 0.9) 100%);
  border-radius: 12px;
  border: 1px solid rgba(255, 255, 255, 0.08);
}

.card-icon {
  width: 44px;
  height: 44px;
  border-radius: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff;
  font-size: 20px;
}

.card-icon.blue { background: rgba(22, 93, 255, 0.2); color: #165DFF; }
.card-icon.red { background: rgba(245, 63, 63, 0.2); color: #F53F3F; }
.card-icon.orange { background: rgba(255, 125, 0, 0.2); color: #FF7D00; }
.card-icon.green { background: rgba(0, 180, 42, 0.2); color: #00B42A; }

.card-value {
  font-size: 24px;
  font-weight: 700;
  color: #fff;
  font-family: 'SF Mono', monospace;
}

.card-label {
  font-size: 12px;
  color: #86909C;
  margin-top: 2px;
}

.charts-row {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 20px;
}

.chart-card.wide {
  grid-column: span 1;
}

.chart-card {
  background: linear-gradient(135deg, rgba(30, 35, 50, 0.95) 0%, rgba(20, 25, 40, 0.9) 100%);
  border-radius: 12px;
  padding: 20px;
  border: 1px solid rgba(255, 255, 255, 0.08);
}

.chart-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
}

.chart-header h3 {
  margin: 0;
  font-size: 16px;
  font-weight: 600;
  color: #e0e0e0;
}

.chart-wrapper {
  width: 100%;
  height: 320px;
}

.section-row {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 20px;
}

.section-card {
  background: linear-gradient(135deg, rgba(30, 35, 50, 0.95) 0%, rgba(20, 25, 40, 0.9) 100%);
  border-radius: 12px;
  padding: 20px;
  border: 1px solid rgba(255, 255, 255, 0.08);
}

.section-header {
  margin-bottom: 16px;
  padding-bottom: 12px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.06);
}

.section-header h3 {
  margin: 0;
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 16px;
  font-weight: 600;
  color: #e0e0e0;
}

.center-name-cell {
  font-weight: 600;
  color: #165DFF;
}

.danger-text {
  color: #F53F3F;
  font-weight: 700;
}

.muted {
  color: #4E5969;
}

.no-data {
  display: flex;
  align-items: center;
  justify-content: center;
  height: 200px;
  color: #4E5969;
  font-size: 14px;
}

.quality-table-wrapper {
  max-height: 380px;
  overflow-y: auto;
}

.splitnn-content {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.splitnn-parties {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.party-card {
  padding: 12px 16px;
  border-radius: 10px;
  background: rgba(0, 0, 0, 0.2);
  border: 1px solid rgba(255, 255, 255, 0.06);
  transition: all 0.2s ease;
}

.party-card.active {
  border-color: rgba(22, 93, 255, 0.3);
  background: rgba(22, 93, 255, 0.05);
}

.party-header {
  display: flex;
  align-items: center;
  gap: 12px;
}

.party-icon {
  width: 36px;
  height: 36px;
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: 700;
  font-size: 12px;
  color: #fff;
}

.party-icon.blue { background: rgba(22, 93, 255, 0.3); }
.party-icon.green { background: rgba(0, 180, 42, 0.3); }
.party-icon.orange { background: rgba(255, 125, 0, 0.3); }
.party-icon.purple { background: rgba(114, 46, 209, 0.3); }

.party-name {
  font-size: 14px;
  font-weight: 600;
  color: #e0e0e0;
}

.party-meta {
  font-size: 11px;
  color: #4E5969;
}

.party-feature-desc {
  margin-top: 8px;
  font-size: 12px;
  color: #86909C;
  padding-left: 48px;
}

.splitnn-diagram {
  margin-top: 8px;
  padding: 16px;
  background: rgba(0, 0, 0, 0.15);
  border-radius: 10px;
}

.diagram-title {
  font-size: 13px;
  font-weight: 600;
  color: #86909C;
  margin-bottom: 12px;
  text-align: center;
}

.diagram-flow {
  display: flex;
  align-items: flex-start;
  justify-content: center;
  gap: 12px;
  flex-wrap: wrap;
}

.diagram-party {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6px;
}

.diagram-box {
  padding: 8px 16px;
  border-radius: 8px;
  font-size: 12px;
  font-weight: 600;
  color: #fff;
  text-align: center;
}

.diagram-box.bottom {
  background: linear-gradient(135deg, rgba(22, 93, 255, 0.4), rgba(0, 180, 170, 0.4));
  border: 1px solid rgba(22, 93, 255, 0.3);
}

.diagram-box.top {
  background: linear-gradient(135deg, rgba(114, 46, 209, 0.4), rgba(22, 93, 255, 0.4));
  border: 1px solid rgba(114, 46, 209, 0.3);
  min-width: 140px;
}

.diagram-arrow {
  font-size: 11px;
  color: #4E5969;
}

.diagram-connector {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6px;
  margin-top: 12px;
  width: 100%;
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

@media (max-width: 1400px) {
  .summary-cards { grid-template-columns: repeat(2, 1fr); }
  .charts-row { grid-template-columns: 1fr; }
  .section-row { grid-template-columns: 1fr; }
}
</style>
