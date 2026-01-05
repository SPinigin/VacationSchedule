<template>
  <div id="app">
    <nav v-if="isAuthenticated" class="navbar">
      <div class="container">
        <div class="nav-content">
          <h1 class="nav-title">Система планирования отпусков</h1>
          <div class="nav-user">
            <span>{{ currentUser?.full_name }}</span>
            <span class="nav-role">({{ getRoleName(currentUser?.role) }})</span>
            <button @click="logout" class="btn btn-secondary">Выход</button>
          </div>
        </div>
        <div class="nav-links">
          <router-link to="/dashboard">Главная</router-link>
          <router-link to="/vacations" v-if="userRole === 'employee'">Мои отпуска</router-link>
          <router-link to="/approvals" v-if="['department_head', 'management_head', 'hr'].includes(userRole)">Согласования</router-link>
          <router-link to="/calendar">Календарь</router-link>
          <router-link to="/admin" v-if="['admin', 'hr'].includes(userRole)">Администрирование</router-link>
        </div>
      </div>
    </nav>
    <router-view />
  </div>
</template>

<script setup>
import { computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from './stores/auth'

const router = useRouter()
const authStore = useAuthStore()

const isAuthenticated = computed(() => authStore.isAuthenticated)
const currentUser = computed(() => authStore.user)
const userRole = computed(() => authStore.user?.role)

const getRoleName = (role) => {
  const roles = {
    'employee': 'Сотрудник',
    'department_head': 'Начальник отдела',
    'management_head': 'Начальник управления',
    'hr': 'HR',
    'admin': 'Администратор'
  }
  return roles[role] || role
}

const logout = () => {
  authStore.logout()
  router.push('/login')
}

onMounted(() => {
  authStore.checkAuth()
})
</script>

<style scoped>
.navbar {
  background-color: #2c3e50;
  color: white;
  padding: 15px 0;
  margin-bottom: 30px;
}

.nav-content {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 15px;
}

.nav-title {
  font-size: 20px;
  font-weight: 600;
}

.nav-user {
  display: flex;
  align-items: center;
  gap: 10px;
}

.nav-role {
  color: #bdc3c7;
  font-size: 14px;
}

.nav-links {
  display: flex;
  gap: 20px;
  border-top: 1px solid rgba(255,255,255,0.1);
  padding-top: 15px;
}

.nav-links a {
  color: white;
  text-decoration: none;
  padding: 8px 16px;
  border-radius: 4px;
  transition: background-color 0.3s;
}

.nav-links a:hover {
  background-color: rgba(255,255,255,0.1);
}

.nav-links a.router-link-active {
  background-color: #3498db;
}
</style>
