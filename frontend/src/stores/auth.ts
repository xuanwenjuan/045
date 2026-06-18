import { defineStore } from 'pinia';
import { ref, computed } from 'vue';
import { login as apiLogin, logout as apiLogout, isAuthenticated, getCurrentUser } from '@/api/auth';
import type { LoginRequest, LoginResponse } from '@/api/auth';

export const useAuthStore = defineStore('auth', () => {
  const token = ref<string | null>(localStorage.getItem('token'));
  const user = ref<LoginResponse['user'] | null>(getCurrentUser());
  const loading = ref(false);

  const isLoggedIn = computed(() => !!token.value);

  const login = async (data: LoginRequest) => {
    loading.value = true;
    try {
      const response = await apiLogin(data);
      token.value = response.access_token;
      user.value = response.user;
      localStorage.setItem('token', response.access_token);
      localStorage.setItem('user', JSON.stringify(response.user));
      return response;
    } finally {
      loading.value = false;
    }
  };

  const logout = () => {
    apiLogout();
    token.value = null;
    user.value = null;
  };

  return {
    token,
    user,
    loading,
    isLoggedIn,
    login,
    logout,
  };
});
