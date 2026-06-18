<template>
  <div class="login-container">
    <div class="login-bg">
      <div class="bg-grid"></div>
      <div class="bg-blobs">
        <div class="blob blob-1"></div>
        <div class="blob blob-2"></div>
        <div class="blob blob-3"></div>
      </div>
    </div>

    <div class="login-card">
      <div class="card-header">
        <div class="logo">
          <div class="logo-icon">
            <el-icon :size="32"><Connection /></el-icon>
          </div>
          <div class="logo-text">
            <h1>联邦学习平台</h1>
            <p>多中心医疗影像辅助诊断系统</p>
          </div>
        </div>
      </div>

      <div class="card-body">
        <h2 class="welcome-title">欢迎回来</h2>
        <p class="welcome-subtitle">请登录您的管理员账号</p>

        <el-form
          ref="loginForm"
          :model="form"
          :rules="rules"
          class="login-form"
          @keyup.enter="handleLogin"
        >
          <el-form-item prop="username">
            <el-input
              v-model="form.username"
              placeholder="用户名"
              size="large"
              :prefix-icon="User"
              class="form-input"
            />
          </el-form-item>

          <el-form-item prop="password">
            <el-input
              v-model="form.password"
              type="password"
              placeholder="密码"
              size="large"
              :prefix-icon="Lock"
              show-password
              class="form-input"
              @keyup.enter="handleLogin"
            />
          </el-form-item>

          <el-button
            type="primary"
            size="large"
            class="login-btn"
            :loading="authStore.loading"
            @click="handleLogin"
          >
            {{ authStore.loading ? '登录中...' : '登 录' }}
          </el-button>
        </el-form>

        <div class="demo-account">
          <el-alert
            title="演示账号"
            type="info"
            :closable="false"
            show-icon
          >
            <div class="account-info">
              <span>用户名: <code>admin</code></span>
              <span>密码: <code>admin123</code></span>
            </div>
          </el-alert>
        </div>
      </div>

      <div class="card-footer">
        <div class="security-info">
          <el-icon :size="14"><Lock /></el-icon>
          <span>TLS 1.3 加密连接</span>
        </div>
        <div class="version">v1.0.0</div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { reactive, ref } from 'vue';
import { useRouter } from 'vue-router';
import { ElMessage, type FormInstance, type FormRules } from 'element-plus';
import { User, Lock, Connection } from '@element-plus/icons-vue';
import { useAuthStore } from '@/stores/auth';

const router = useRouter();
const authStore = useAuthStore();
const loginForm = ref<FormInstance>();

const form = reactive({
  username: 'admin',
  password: 'admin123',
});

const rules: FormRules = {
  username: [{ required: true, message: '请输入用户名', trigger: 'blur' }],
  password: [{ required: true, message: '请输入密码', trigger: 'blur' }],
};

const handleLogin = async () => {
  try {
    await loginForm.value?.validate();
    await authStore.login(form);
    ElMessage.success('登录成功');
    router.push('/');
  } catch (error: any) {
    console.error('Login failed:', error);
  }
};
</script>

<style scoped>
.login-container {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  position: relative;
  overflow: hidden;
  background: #0E1116;
}

.login-bg {
  position: absolute;
  inset: 0;
  overflow: hidden;
}

.bg-grid {
  position: absolute;
  inset: 0;
  background-image:
    linear-gradient(rgba(22, 93, 255, 0.03) 1px, transparent 1px),
    linear-gradient(90deg, rgba(22, 93, 255, 0.03) 1px, transparent 1px);
  background-size: 50px 50px;
}

.bg-blobs {
  position: absolute;
  inset: 0;
}

.blob {
  position: absolute;
  border-radius: 50%;
  filter: blur(80px);
  opacity: 0.3;
  animation: float 20s infinite ease-in-out;
}

.blob-1 {
  width: 400px;
  height: 400px;
  background: #165DFF;
  top: -100px;
  left: -100px;
}

.blob-2 {
  width: 300px;
  height: 300px;
  background: #00B42A;
  bottom: -50px;
  right: -50px;
  animation-delay: -5s;
}

.blob-3 {
  width: 250px;
  height: 250px;
  background: #722ED1;
  top: 50%;
  left: 50%;
  animation-delay: -10s;
}

@keyframes float {
  0%, 100% { transform: translate(0, 0) scale(1); }
  25% { transform: translate(30px, -30px) scale(1.1); }
  50% { transform: translate(-20px, 20px) scale(0.95); }
  75% { transform: translate(20px, 30px) scale(1.05); }
}

.login-card {
  width: 420px;
  background: linear-gradient(135deg, rgba(30, 35, 50, 0.95) 0%, rgba(20, 25, 40, 0.9) 100%);
  backdrop-filter: blur(20px);
  border-radius: 20px;
  border: 1px solid rgba(255, 255, 255, 0.08);
  box-shadow: 0 25px 80px rgba(0, 0, 0, 0.4);
  overflow: hidden;
  position: relative;
  z-index: 1;
}

.card-header {
  padding: 32px 32px 24px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.06);
}

.logo {
  display: flex;
  align-items: center;
  gap: 16px;
}

.logo-icon {
  width: 56px;
  height: 56px;
  background: linear-gradient(135deg, #165DFF 0%, #00B4AA 100%);
  border-radius: 14px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff;
  box-shadow: 0 8px 24px rgba(22, 93, 255, 0.3);
}

.logo-text h1 {
  margin: 0 0 4px 0;
  font-size: 20px;
  font-weight: 700;
  color: #fff;
  letter-spacing: 0.5px;
}

.logo-text p {
  margin: 0;
  font-size: 12px;
  color: #86909C;
}

.card-body {
  padding: 32px;
}

.welcome-title {
  margin: 0 0 8px 0;
  font-size: 24px;
  font-weight: 700;
  color: #fff;
}

.welcome-subtitle {
  margin: 0 0 24px 0;
  font-size: 14px;
  color: #86909C;
}

.form-input {
  margin-bottom: 4px;
}

.form-input :deep(.el-input__wrapper) {
  background: rgba(0, 0, 0, 0.2);
  border: 1px solid rgba(255, 255, 255, 0.08);
  box-shadow: none;
  border-radius: 10px;
  padding: 0 16px;
  transition: all 0.3s ease;
}

.form-input :deep(.el-input__wrapper:hover) {
  border-color: rgba(22, 93, 255, 0.5);
}

.form-input :deep(.el-input__wrapper.is-focus) {
  border-color: #165DFF;
  box-shadow: 0 0 0 3px rgba(22, 93, 255, 0.15);
}

.form-input :deep(.el-input__inner) {
  color: #fff;
}

.form-input :deep(.el-input__placeholder) {
  color: #4E5969;
}

.login-btn {
  width: 100%;
  height: 48px;
  margin-top: 8px;
  font-size: 16px;
  font-weight: 600;
  border-radius: 10px;
  background: linear-gradient(135deg, #165DFF 0%, #00B4AA 100%);
  border: none;
  box-shadow: 0 8px 24px rgba(22, 93, 255, 0.3);
  transition: all 0.3s ease;
}

.login-btn:hover {
  transform: translateY(-2px);
  box-shadow: 0 12px 32px rgba(22, 93, 255, 0.4);
}

.login-btn:active {
  transform: translateY(0);
}

.demo-account {
  margin-top: 24px;
}

.demo-account :deep(.el-alert) {
  background: rgba(22, 93, 255, 0.08);
  border: 1px solid rgba(22, 93, 255, 0.2);
  border-radius: 10px;
}

.demo-account :deep(.el-alert__title) {
  color: #165DFF;
  font-size: 13px;
  font-weight: 600;
}

.account-info {
  margin-top: 8px;
  display: flex;
  gap: 20px;
  font-size: 13px;
  color: #86909C;
}

.account-info code {
  background: rgba(0, 0, 0, 0.3);
  padding: 2px 8px;
  border-radius: 4px;
  color: #165DFF;
  font-family: 'SF Mono', monospace;
}

.card-footer {
  padding: 16px 32px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  border-top: 1px solid rgba(255, 255, 255, 0.06);
  background: rgba(0, 0, 0, 0.1);
}

.security-info {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  color: #00B42A;
}

.version {
  font-size: 12px;
  color: #4E5969;
  font-family: 'SF Mono', monospace;
}
</style>
