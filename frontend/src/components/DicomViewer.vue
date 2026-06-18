<template>
  <div class="dicom-viewer" ref="containerRef">
    <div v-if="loading" class="loading-overlay">
      <el-icon class="loading-icon"><Loading /></el-icon>
      <span>正在加载DICOM影像...</span>
    </div>
    <div v-else-if="error" class="error-message">
      <el-icon><Warning /></el-icon>
      <span>{{ error }}</span>
    </div>
    <canvas ref="canvasRef" class="dicom-canvas"></canvas>
    <div v-if="imageData && !error" class="viewer-controls">
      <div class="control-group">
        <label>窗宽 (WW):</label>
        <el-slider
          v-model="windowWidth"
          :min="1"
          :max="2000"
          :step="1"
          @input="applyWindow"
          style="width: 120px; margin: 0 10px;"
        />
        <span>{{ windowWidth }}</span>
      </div>
      <div class="control-group">
        <label>窗位 (WL):</label>
        <el-slider
          v-model="windowLevel"
          :min="-1000"
          :max="1000"
          :step="1"
          @input="applyWindow"
          style="width: 120px; margin: 0 10px;"
        />
        <span>{{ windowLevel }}</span>
      </div>
      <div class="info-group">
        <span v-if="imageInfo.patientName">患者: {{ imageInfo.patientName }}</span>
        <span v-if="imageInfo.studyDate">检查日期: {{ imageInfo.studyDate }}</span>
        <span v-if="imageInfo.modality"> modality: {{ imageInfo.modality }}</span>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, watch, onMounted, nextTick } from 'vue';
import { Loading, Warning } from '@element-plus/icons-vue';
import dicomParser from 'dicom-parser';

const props = defineProps<{
  file?: File | null;
  dicomData?: ArrayBuffer | null;
}>();

const containerRef = ref<HTMLDivElement>();
const canvasRef = ref<HTMLCanvasElement>();
const loading = ref(false);
const error = ref<string | null>(null);
const imageData = ref<ImageData | null>(null);
const pixelData = ref<Int16Array | null>(null);
const windowWidth = ref(1500);
const windowLevel = ref(-500);

const imageInfo = ref({
  patientName: '',
  studyDate: '',
  modality: '',
  rows: 0,
  cols: 0,
});

const parseDicom = async (buffer: ArrayBuffer) => {
  loading.value = true;
  error.value = null;
  try {
    const dataSet = dicomParser.parseDicom(new Uint8Array(buffer));

    imageInfo.value.patientName = dataSet.string('x00100010') || '';
    imageInfo.value.studyDate = dataSet.string('x00080020') || '';
    imageInfo.value.modality = dataSet.string('x00080060') || '';
    imageInfo.value.rows = dataSet.uint16('x00280010') || 0;
    imageInfo.value.cols = dataSet.uint16('x00280011') || 0;

    const pixelDataElement = dataSet.elements.x7fe00010;
    if (!pixelDataElement) {
      throw new Error('DICOM文件中没有像素数据');
    }

    pixelData.value = new Int16Array(
      buffer,
      pixelDataElement.dataOffset,
      pixelDataElement.length / 2
    );

    const rescaleSlope = dataSet.floatString('x00281053') || 1;
    const rescaleIntercept = dataSet.floatString('x00281052') || 0;

    if (rescaleSlope !== 1 || rescaleIntercept !== 0) {
      const huData = new Int16Array(pixelData.value.length);
      for (let i = 0; i < pixelData.value.length; i++) {
        huData[i] = Math.round(pixelData.value[i] * rescaleSlope + rescaleIntercept);
      }
      pixelData.value = huData;
    }

    const ww = dataSet.intString('x00281051') || 1500;
    const wl = dataSet.intString('x00281050') || -500;
    windowWidth.value = ww;
    windowLevel.value = wl;

    await nextTick();
    renderImage();
  } catch (e: any) {
    error.value = e.message || '解析DICOM文件失败';
    console.error('DICOM parse error:', e);
  } finally {
    loading.value = false;
  }
};

const applyWindow = () => {
  if (pixelData.value && imageInfo.value.rows && imageInfo.value.cols) {
    renderImage();
  }
};

const renderImage = () => {
  if (!canvasRef.value || !pixelData.value) return;

  const canvas = canvasRef.value;
  const ctx = canvas.getContext('2d');
  if (!ctx) return;

  const { rows, cols } = imageInfo.value;
  canvas.width = cols;
  canvas.height = rows;

  imageData.value = ctx.createImageData(cols, rows);
  const data = imageData.value.data;

  const ww = windowWidth.value;
  const wl = windowLevel.value;
  const lowerBound = wl - ww / 2;
  const upperBound = wl + ww / 2;

  for (let i = 0; i < pixelData.value.length; i++) {
    const hu = pixelData.value[i];
    let pixelValue: number;

    if (hu <= lowerBound) {
      pixelValue = 0;
    } else if (hu >= upperBound) {
      pixelValue = 255;
    } else {
      pixelValue = Math.round(((hu - lowerBound) / ww) * 255);
    }

    const idx = i * 4;
    data[idx] = pixelValue;
    data[idx + 1] = pixelValue;
    data[idx + 2] = pixelValue;
    data[idx + 3] = 255;
  }

  ctx.putImageData(imageData.value, 0, 0);
};

watch(
  () => props.file,
  async (newFile) => {
    if (newFile) {
      const buffer = await newFile.arrayBuffer();
      parseDicom(buffer);
    }
  }
);

watch(
  () => props.dicomData,
  (newData) => {
    if (newData) {
      parseDicom(newData);
    }
  }
);

onMounted(() => {
  if (props.dicomData) {
    parseDicom(props.dicomData);
  }
});

defineExpose({ parseDicom });
</script>

<style scoped>
.dicom-viewer {
  position: relative;
  width: 100%;
  min-height: 400px;
  background: #1a1a2e;
  border-radius: 8px;
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

.loading-overlay {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  background: rgba(0, 0, 0, 0.8);
  color: #fff;
  gap: 12px;
  z-index: 10;
}

.loading-icon {
  font-size: 40px;
  animation: spin 1s linear infinite;
}

@keyframes spin {
  from { transform: rotate(0deg); }
  to { transform: rotate(360deg); }
}

.error-message {
  position: absolute;
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%);
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
  color: #f56c6c;
  text-align: center;
  padding: 20px;
}

.dicom-canvas {
  flex: 1;
  width: 100%;
  object-fit: contain;
}

.viewer-controls {
  padding: 12px 16px;
  background: rgba(0, 0, 0, 0.6);
  border-top: 1px solid rgba(255, 255, 255, 0.1);
  display: flex;
  flex-wrap: wrap;
  gap: 20px;
  align-items: center;
  color: #fff;
}

.control-group {
  display: flex;
  align-items: center;
  gap: 8px;
}

.control-group label {
  font-size: 13px;
  color: #ccc;
  min-width: 60px;
}

.control-group span {
  font-family: monospace;
  font-size: 13px;
  min-width: 40px;
  text-align: right;
}

.info-group {
  margin-left: auto;
  display: flex;
  gap: 16px;
  font-size: 12px;
  color: #aaa;
}
</style>
