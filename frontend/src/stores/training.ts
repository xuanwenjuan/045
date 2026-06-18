import { defineStore } from 'pinia';
import { ref, onMounted, onUnmounted } from 'vue';
import { getCurrentModel, getCenterStatuses, getAccuracyHistory } from '@/api/dashboard';
import { getTrainingStatus as apiGetTrainingStatus, startTraining as apiStartTraining, stopTraining as apiStopTraining } from '@/api/training';
import type { GlobalModel, CenterStatus, TrainingConfig } from '@/types';

export const useTrainingStore = defineStore('training', () => {
  const isRunning = ref(false);
  const currentRound = ref(0);
  const status = ref('idle');
  const message = ref('');
  const currentModel = ref<GlobalModel | null>(null);
  const centerStatuses = ref<CenterStatus[]>([]);
  const accuracyHistory = ref<{ round: number; accuracy: number }[]>([]);
  const loading = ref(false);
  let refreshInterval: ReturnType<typeof setInterval> | null = null;

  const fetchStatus = async () => {
    try {
      const [statusData, modelData, centersData, historyData] = await Promise.all([
        apiGetTrainingStatus(),
        getCurrentModel(),
        getCenterStatuses(),
        getAccuracyHistory(),
      ]);
      isRunning.value = statusData.is_running;
      currentRound.value = statusData.current_round;
      status.value = statusData.status;
      message.value = statusData.message;
      currentModel.value = modelData;
      centerStatuses.value = centersData;
      accuracyHistory.value = historyData;
    } catch (error) {
      console.error('Failed to fetch training status:', error);
    }
  };

  const startTraining = async (config: TrainingConfig) => {
    loading.value = true;
    try {
      const result = await apiStartTraining(config);
      if (result.success) {
        isRunning.value = true;
        startAutoRefresh();
      }
      return result;
    } finally {
      loading.value = false;
    }
  };

  const stopTraining = async () => {
    loading.value = true;
    try {
      const result = await apiStopTraining();
      if (result.success) {
        isRunning.value = false;
        stopAutoRefresh();
      }
      return result;
    } finally {
      loading.value = false;
    }
  };

  const startAutoRefresh = () => {
    if (refreshInterval) return;
    refreshInterval = setInterval(fetchStatus, 3000);
  };

  const stopAutoRefresh = () => {
    if (refreshInterval) {
      clearInterval(refreshInterval);
      refreshInterval = null;
    }
  };

  onMounted(() => {
    fetchStatus();
    startAutoRefresh();
  });

  onUnmounted(() => {
    stopAutoRefresh();
  });

  return {
    isRunning,
    currentRound,
    status,
    message,
    currentModel,
    centerStatuses,
    accuracyHistory,
    loading,
    fetchStatus,
    startTraining,
    stopTraining,
    startAutoRefresh,
    stopAutoRefresh,
  };
});
