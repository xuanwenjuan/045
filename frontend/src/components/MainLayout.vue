<template>
  <div class="main-layout">
    <aside class="sidebar">
      <div class="sidebar-header">
        <div class="logo">
          <div class="logo-icon">
            <el-icon :size="24"><Connection /></el-icon>
          </div>
          <div class="logo-text">
            <h2>联邦学习</h2>
            <span>医疗影像诊断平台</span>
          </div>
        </div>
      </div>

      <nav class="sidebar-nav">
        <el-menu
          :default-active="activeMenu"
          class="nav-menu"
          background-color="transparent"
          text-color="#86909C"
          active-text-color="#165DFF"
          :collapse="false"
          router
        >
          <el-menu-item index="/">
            <el-icon><DataAnalysis /></el-icon>
            <span>仪表盘</span>
          </el-menu-item>
          <el-menu-item index="/upload">
            <el-icon><Upload /></el-icon>
            <span>影像上传</span>
          </el-menu-item>
          <el-menu-item index="/training">
            <el-icon><Cpu /></el-icon>
            <span>训练监控</span>
          </el-menu-item>
          <el-menu-item index="/analytics">
            <el-icon><TrendCharts /></el-icon>
            <span>质量分析</span>
          </el-menu-item>
          <el-menu-item index="/models">
            <el-icon><Collection /></el-icon>
            <span>模型管理</span>
          </el-menu-item>
          <el-menu-item index="/centers">
            <el-icon><OfficeBuilding /></el-icon>
            <span>中心管理</span>
          </el-menu-item>
          <el-menu-item index="/logs">
            <el-icon><Document /></el-icon>
            <span>日志检索</span>
          </el-menu-item>
        </el-menu>
      </nav>

      <div class="sidebar-footer">
        <div class="training-status" :class="{ active: trainingStore.isRunning }">
          <div class="status-dot"></div>
          <div class="status-info">
            <span class="status-label">训练状态</span>
            <span class="status-value">
              {{ trainingStore.isRunning ? '训练中' : '已停止' }}
              <span v-if="trainingStore.isRunning" class="round-info">
                · 第 {{ trainingStore.currentRound }} 轮
              </span>
            </span>
          </div>
        </div>
      </div>
    </aside>

    <div class="main-content">
      <header class="top-header">
        <div class="header-left">
          <el-breadcrumb separator="/">
            <el-breadcrumb-item
              v-for="item in breadcrumbs"
              :key="item.path"
              :to="item.path"
            >
              {{ item.title }}
            </el-breadcrumb-item>
          </el-breadcrumb>
        </div>

        <div class="header-right">
          <el-tooltip content="刷新数据">
            <el-button
              type="text"
              :icon="Refresh"
              class="header-btn"
              :loading="refreshing"
              @click="handleRefresh"
            />
          </el-tooltip>

          <el-dropdown @command="handleCommand">
            <div class="user-info">
              <div class="user-avatar">
                {{ authStore.user?.username?.charAt(0).toUpperCase() }}
              </div>
              <div class="user-details">
                <span class="username">{{ authStore.user?.username }}</span>
                <span class="role">{{ authStore.user?.role === 'admin' ? '系统管理员' : '用户' }}</span>
              </div>
              <el-icon><ArrowDown /></el-icon>
            </div>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item command="profile">
                  <el-icon><User /></el-icon>个人信息
                </el-dropdown-item>
                <el-dropdown-item divided command="logout">
                  <el-icon><SwitchButton /></el-icon>退出登录
                </el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
      </header>

      <main class="page-content">
        <router-view v-slot="{ Component }">
          <transition name="fade" mode="out-in">
            <component :is="Component" />
          </transition>
        </router-view>
      </main>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import { ElMessage, ElMessageBox } from 'element-plus';
import {
  Connection,
  DataAnalysis,
  Upload,
  Cpu,
  TrendCharts,
  Collection,
  OfficeBuilding,
  Document,
  Refresh,
  User,
  SwitchButton,
  ArrowDown,
} from '@element-plus/icons-vue';
import { useAuthStore } from '@/stores/auth';
import { useTrainingStore } from '@/stores/training';

const route = useRoute();
const router = useRouter();
const authStore = useAuthStore();
const trainingStore = useTrainingStore();
const refreshing = ref(false);

const activeMenu = computed(() => route.path);

const breadcrumbs = computed(() => {
  const paths: { title: string; path: string }[] = [];
  const titles: Record<string, string> = {
    '/': '仪表盘',
    '/upload': '影像上传',
    '/training': '训练监控',
    '/analytics': '质量分析',
    '/models': '模型管理',
    '/centers': '中心管理',
    '/logs': '日志检索',
  };

  paths.push({ title: '首页', path: '/' });

  if (route.path !== '/') {
    paths.push({ title: titles[route.path] || route.path, path: route.path });
  }

  return paths;
});

const handleRefresh = async () => {
  refreshing.value = true;
  try {
    await trainingStore.fetchStatus();
    ElMessage.success('数据已刷新');
  } finally {
    refreshing.value = false;
  }
};

const handleCommand = async (command: string) => {
  if (command === 'logout') {
    try {
      await ElMessageBox.confirm('确定要退出登录吗？', '提示', {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning',
      });
      authStore.logout();
      router.push('/login');
      ElMessage.success('已退出登录');
    } catch {
      // User cancelled
    }
  }
};

watch(
  () => authStore.isLoggedIn,
  (isLoggedIn) => {
    if (!isLoggedIn) {
      router.push('/login');
    }
  }
);
</script>

<style scoped>
.main-layout {
  display: flex;
  min-height: 100vh;
  background: #0E1116;
}

.sidebar {
  width: 260px;
  background: linear-gradient(180deg, #141924 0%, #0E1116 100%);
  border-right: 1px solid rgba(255, 255, 255, 0.06);
  display: flex;
  flex-direction: column;
  position: fixed;
  top: 0;
  left: 0;
  bottom: 0;
  z-index: 100;
}

.sidebar-header {
  padding: 24px 20px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.06);
}

.logo {
  display: flex;
  align-items: center;
  gap: 12px;
}

.logo-icon {
  width: 44px;
  height: 44px;
  background: linear-gradient(135deg, #165DFF 0%, #00B4AA 100%);
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff;
  box-shadow: 0 8px 20px rgba(22, 93, 255, 0.3);
}

.logo-text h2 {
  margin: 0 0 2px 0;
  font-size: 16px;
  font-weight: 700;
  color: #fff;
}

.logo-text span {
  font-size: 11px;
  color: #4E5969;
}

.sidebar-nav {
  flex: 1;
  padding: 16px 12px;
  overflow-y: auto;
}

.nav-menu {
  border: none;
}

.nav-menu :deep(.el-menu-item) {
  height: 48px;
  border-radius: 10px;
  margin-bottom: 4px;
  padding: 0 16px;
  transition: all 0.2s ease;
}

.nav-menu :deep(.el-menu-item:hover) {
  background: rgba(22, 93, 255, 0.08);
  color: #fff;
}

.nav-menu :deep(.el-menu-item.is-active) {
  background: linear-gradient(90deg, rgba(22, 93, 255, 0.15) 0%, transparent 100%);
  border-left: 3px solid #165DFF;
  color: #165DFF;
}

.nav-menu :deep(.el-menu-item .el-icon) {
  font-size: 18px;
  margin-right: 12px;
}

.sidebar-footer {
  padding: 16px;
  border-top: 1px solid rgba(255, 255, 255, 0.06);
}

.training-status {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px;
  border-radius: 10px;
  background: rgba(0, 0, 0, 0.2);
  transition: all 0.3s ease;
}

.training-status.active {
  background: rgba(255, 125, 0, 0.1);
}

.status-dot {
  width: 10px;
  height: 10px;
  border-radius: 50%;
  background: #86909C;
  position: relative;
  flex-shrink: 0;
}

.training-status.active .status-dot {
  background: #FF7D00;
  box-shadow: 0 0 12px rgba(255, 125, 0, 0.6);
}

.training-status.active .status-dot::after {
  content: '';
  position: absolute;
  inset: -4px;
  border-radius: 50%;
  background: #FF7D00;
  opacity: 0.3;
  animation: pulse 1.5s infinite;
}

@keyframes pulse {
  0%, 100% { opacity: 0.3; transform: scale(1); }
  50% { opacity: 0.6; transform: scale(1.2); }
}

.status-info {
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
}

.status-label {
  font-size: 11px;
  color: #4E5969;
  text-transform: uppercase;
  letter-spacing: 0.5px;
}

.status-value {
  font-size: 13px;
  font-weight: 600;
  color: #fff;
}

.round-info {
  color: #FF7D00;
  font-weight: 500;
}

.main-content {
  flex: 1;
  margin-left: 260px;
  display: flex;
  flex-direction: column;
  min-height: 100vh;
}

.top-header {
  height: 64px;
  background: rgba(20, 25, 36, 0.8);
  backdrop-filter: blur(10px);
  border-bottom: 1px solid rgba(255, 255, 255, 0.06);
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 24px;
  position: sticky;
  top: 0;
  z-index: 50;
}

.header-left {
  flex: 1;
}

.header-right {
  display: flex;
  align-items: center;
  gap: 16px;
}

.header-btn {
  color: #86909C;
  font-size: 18px;
}

.header-btn:hover {
  color: #165DFF;
}

.user-info {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 6px 12px 6px 6px;
  border-radius: 10px;
  cursor: pointer;
  transition: background 0.2s ease;
}

.user-info:hover {
  background: rgba(255, 255, 255, 0.05);
}

.user-avatar {
  width: 36px;
  height: 36px;
  background: linear-gradient(135deg, #165DFF 0%, #722ED1 100%);
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff;
  font-weight: 700;
  font-size: 14px;
}

.user-details {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.username {
  font-size: 13px;
  font-weight: 600;
  color: #fff;
  line-height: 1.2;
}

.role {
  font-size: 11px;
  color: #4E5969;
  line-height: 1.2;
}

.page-content {
  flex: 1;
  padding: 24px;
  overflow-y: auto;
}

.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.2s ease, transform 0.2s ease;
}

.fade-enter-from {
  opacity: 0;
  transform: translateY(10px);
}

.fade-leave-to {
  opacity: 0;
  transform: translateY(-10px);
}
</style>
