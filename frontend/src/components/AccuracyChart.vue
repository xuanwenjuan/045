<template>
  <div class="chart-container" ref="chartRef"></div>
</template>

<script setup lang="ts">
import { ref, watch, onMounted, onUnmounted, nextTick } from 'vue';
import * as echarts from 'echarts';

const props = defineProps<{
  data: { round: number; accuracy: number }[];
  title?: string;
  height?: string;
}>();

const chartRef = ref<HTMLDivElement>();
let chart: echarts.ECharts | null = null;

const initChart = async () => {
  await nextTick();
  if (!chartRef.value) return;

  chart = echarts.init(chartRef.value, 'dark');
  renderChart();

  const handleResize = () => chart?.resize();
  window.addEventListener('resize', handleResize);
};

const renderChart = () => {
  if (!chart || !props.data.length) return;

  const option: echarts.EChartsOption = {
    title: {
      text: props.title || '全局模型准确率趋势',
      textStyle: {
        color: '#e0e0e0',
        fontSize: 16,
        fontWeight: 500,
      },
      left: 10,
      top: 10,
    },
    tooltip: {
      trigger: 'axis',
      backgroundColor: 'rgba(30, 30, 50, 0.95)',
      borderColor: '#165DFF',
      textStyle: { color: '#fff' },
      formatter: (params: any) => {
        const data = params[0];
        return `第 ${data.name} 轮<br/>准确率: <b>${(data.value * 100).toFixed(2)}%</b>`;
      },
    },
    grid: {
      left: '60px',
      right: '30px',
      top: '60px',
      bottom: '40px',
    },
    xAxis: {
      type: 'category',
      name: '训练轮次',
      nameTextStyle: { color: '#888' },
      data: props.data.map((d) => d.round),
      axisLine: { lineStyle: { color: '#444' } },
      axisLabel: { color: '#aaa' },
    },
    yAxis: {
      type: 'value',
      name: '准确率',
      nameTextStyle: { color: '#888' },
      min: 0.5,
      max: 1,
      axisLine: { lineStyle: { color: '#444' } },
      axisLabel: {
        color: '#aaa',
        formatter: (value: number) => `${(value * 100).toFixed(0)}%`,
      },
      splitLine: { lineStyle: { color: 'rgba(255, 255, 255, 0.05)' } },
    },
    series: [
      {
        type: 'line',
        data: props.data.map((d) => d.accuracy),
        smooth: true,
        symbol: 'circle',
        symbolSize: 8,
        lineStyle: {
          width: 3,
          color: {
            type: 'linear',
            x: 0, y: 0, x2: 1, y2: 0,
            colorStops: [
              { offset: 0, color: '#165DFF' },
              { offset: 1, color: '#00B42A' },
            ],
          },
        },
        itemStyle: {
          color: '#165DFF',
          borderColor: '#fff',
          borderWidth: 2,
        },
        areaStyle: {
          color: {
            type: 'linear',
            x: 0, y: 0, x2: 0, y2: 1,
            colorStops: [
              { offset: 0, color: 'rgba(22, 93, 255, 0.3)' },
              { offset: 1, color: 'rgba(22, 93, 255, 0.02)' },
            ],
          },
        },
      },
    ],
  };

  chart.setOption(option);
};

watch(
  () => props.data,
  () => renderChart(),
  { deep: true }
);

onMounted(() => {
  initChart();
});

onUnmounted(() => {
  chart?.dispose();
});
</script>

<style scoped>
.chart-container {
  width: 100%;
  height: v-bind('height || "350px"');
  background: linear-gradient(135deg, rgba(14, 17, 22, 0.95) 0%, rgba(20, 25, 35, 0.9) 100%);
  border-radius: 12px;
  border: 1px solid rgba(22, 93, 255, 0.2);
}
</style>
