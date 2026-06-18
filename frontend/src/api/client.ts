import axios from 'axios';
import { ElMessage } from 'element-plus';

const apiClient = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || 'https://localhost:8000/api',
  timeout: 30000,
  withCredentials: false,
});

apiClient.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('token');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => {
    return Promise.reject(error);
  }
);

apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response) {
      if (error.response.status === 401) {
        localStorage.removeItem('token');
        localStorage.removeItem('user');
        window.location.href = '/login';
      }
      const message = error.response.data?.detail || error.message;
      ElMessage.error(message);
    } else if (error.request) {
      ElMessage.error('网络请求失败，请检查服务器连接');
    } else {
      ElMessage.error('请求配置错误');
    }
    return Promise.reject(error);
  }
);

export default apiClient;
