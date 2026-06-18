import { createRouter, createWebHistory } from 'vue-router';
import MainLayout from '@/components/MainLayout.vue';
import LoginPage from '@/pages/LoginPage.vue';
import HomePage from '@/pages/HomePage.vue';
import UploadPage from '@/pages/UploadPage.vue';
import TrainingPage from '@/pages/TrainingPage.vue';
import ModelsPage from '@/pages/ModelsPage.vue';
import CentersPage from '@/pages/CentersPage.vue';
import LogsPage from '@/pages/LogsPage.vue';
import AnalyticsPage from '@/pages/AnalyticsPage.vue';
import { isAuthenticated } from '@/api/auth';

const routes: any[] = [
  {
    path: '/login',
    name: 'login',
    component: LoginPage,
    meta: { requiresAuth: false },
  },
  {
    path: '/',
    component: MainLayout,
    meta: { requiresAuth: true },
    children: [
      {
        path: '',
        name: 'home',
        component: HomePage,
      },
      {
        path: 'upload',
        name: 'upload',
        component: UploadPage,
      },
      {
        path: 'training',
        name: 'training',
        component: TrainingPage,
      },
      {
        path: 'analytics',
        name: 'analytics',
        component: AnalyticsPage,
      },
      {
        path: 'models',
        name: 'models',
        component: ModelsPage,
      },
      {
        path: 'centers',
        name: 'centers',
        component: CentersPage,
      },
      {
        path: 'logs',
        name: 'logs',
        component: LogsPage,
      },
    ],
  },
  {
    path: '/:pathMatch(.*)*',
    redirect: '/',
  },
];

const router = createRouter({
  history: createWebHistory(),
  routes,
});

router.beforeEach((to, _from, next) => {
  const requiresAuth = to.matched.some((record) => record.meta.requiresAuth);
  const loggedIn = isAuthenticated();

  if (requiresAuth && !loggedIn) {
    next({ path: '/login', query: { redirect: to.fullPath } });
  } else if (to.path === '/login' && loggedIn) {
    next({ path: '/' });
  } else {
    next();
  }
});

export default router;
