<template>
  <div class="stat-card" :style="{ background: gradientBg }">
    <div class="stat-content">
      <div class="stat-header">
        <div class="stat-icon" :style="{ background: iconBg }">
          <el-icon :size="20"><component :is="icon" /></el-icon>
        </div>
        <span class="stat-title">{{ title }}</span>
      </div>
      <div class="stat-main">
        <span class="stat-value" :class="{ 'value-percent': isPercent }">
          {{ isPercent ? (value * 100).toFixed(1) + '%' : value }}
        </span>
        <span v-if="subtext" class="stat-subtext">{{ subtext }}</span>
      </div>
      <div v-if="trend !== undefined" class="stat-trend" :class="trendClass">
        <el-icon>
          <component :is="trend >= 0 ? 'ArrowUp' : 'ArrowDown'" />
        </el-icon>
        <span>{{ Math.abs(trend).toFixed(1) }}%</span>
      </div>
    </div>
    <div class="stat-decoration">
      <div class="deco-circle" :style="{ background: iconBg }"></div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue';
import { Activity, Users, Cpu, Target, ArrowUp, ArrowDown } from 'lucide-vue-next';

const props = defineProps<{
  title: string;
  value: number | string;
  icon: string;
  color?: 'blue' | 'green' | 'orange' | 'purple';
  isPercent?: boolean;
  subtext?: string;
  trend?: number;
}>();

const iconComponents: Record<string, any> = {
  Activity,
  Users,
  Cpu,
  Target,
  ArrowUp,
  ArrowDown,
};

const colorSchemes = {
  blue: {
    gradient: 'linear-gradient(135deg, rgba(22, 93, 255, 0.95) 0%, rgba(0, 180, 190, 0.85) 100%)',
    icon: 'rgba(255, 255, 255, 0.2)',
  },
  green: {
    gradient: 'linear-gradient(135deg, rgba(0, 180, 42, 0.95) 0%, rgba(15, 198, 194, 0.85) 100%)',
    icon: 'rgba(255, 255, 255, 0.2)',
  },
  orange: {
    gradient: 'linear-gradient(135deg, rgba(255, 125, 0, 0.95) 0%, rgba(255, 195, 0, 0.85) 100%)',
    icon: 'rgba(255, 255, 255, 0.2)',
  },
  purple: {
    gradient: 'linear-gradient(135deg, rgba(114, 46, 209, 0.95) 0%, rgba(72, 187, 255, 0.85) 100%)',
    icon: 'rgba(255, 255, 255, 0.2)',
  },
};

const scheme = computed(() => colorSchemes[props.color || 'blue']);
const gradientBg = computed(() => scheme.value.gradient);
const iconBg = computed(() => scheme.value.icon);

const trendClass = computed(() => ({
  'trend-up': props.trend !== undefined && props.trend >= 0,
  'trend-down': props.trend !== undefined && props.trend < 0,
}));
</script>

<style scoped>
.stat-card {
  position: relative;
  border-radius: 16px;
  padding: 24px;
  overflow: hidden;
  color: #fff;
  transition: all 0.3s ease;
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.15);
}

.stat-card:hover {
  transform: translateY(-4px);
  box-shadow: 0 12px 40px rgba(0, 0, 0, 0.25);
}

.stat-content {
  position: relative;
  z-index: 2;
}

.stat-header {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 16px;
}

.stat-icon {
  width: 40px;
  height: 40px;
  border-radius: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.stat-title {
  font-size: 14px;
  font-weight: 500;
  opacity: 0.9;
}

.stat-main {
  margin-bottom: 8px;
}

.stat-value {
  font-size: 32px;
  font-weight: 700;
  font-family: 'SF Mono', 'JetBrains Mono', monospace;
  letter-spacing: -1px;
}

.stat-subtext {
  display: block;
  font-size: 12px;
  opacity: 0.75;
  margin-top: 4px;
}

.stat-trend {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 13px;
  font-weight: 500;
}

.trend-up {
  color: #b7f0c3;
}

.trend-down {
  color: #ffccc7;
}

.stat-decoration {
  position: absolute;
  top: -40px;
  right: -40px;
  z-index: 1;
}

.deco-circle {
  width: 160px;
  height: 160px;
  border-radius: 50%;
  opacity: 0.15;
  filter: blur(20px);
}
</style>
