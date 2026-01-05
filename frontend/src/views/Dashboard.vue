<template>
  <div class="container">
    <h1>Главная</h1>
    <div class="dashboard-grid">
      <div class="card">
        <h2>Добро пожаловать, {{ user?.full_name }}!</h2>
        <p>Ваша роль: <strong>{{ getRoleName(user?.role) }}</strong></p>
      </div>
      
      <div class="card" v-if="submissionPeriod">
        <h3>Период подачи заявок</h3>
        <p>
          <strong>Год:</strong> {{ submissionPeriod.year }}<br>
          <strong>С:</strong> {{ formatDate(submissionPeriod.start_date) }}<br>
          <strong>По:</strong> {{ formatDate(submissionPeriod.end_date) }}<br>
          <span :class="['badge', isPeriodActive ? 'badge-success' : 'badge-danger']">
            {{ isPeriodActive ? 'Активен' : 'Закрыт' }}
          </span>
        </p>
      </div>
      
      <div class="card" v-if="user?.role === 'employee'">
        <h3>Мои отпуска</h3>
        <p>Всего дней основного отпуска: {{ vacationStats.main }} / {{ settings.main_vacation_days }}</p>
        <p>Всего дней дополнительного отпуска: {{ vacationStats.additional }} / {{ settings.additional_vacation_days }}</p>
        <router-link to="/vacations" class="btn btn-primary">Управление отпусками</router-link>
      </div>
      
      <div class="card" v-if="['department_head', 'management_head', 'hr'].includes(user?.role)">
        <h3>Ожидают согласования</h3>
        <p>Количество: {{ pendingCount }}</p>
        <router-link to="/approvals" class="btn btn-primary">Перейти к согласованиям</router-link>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useAuthStore } from '../stores/auth'
import api from '../services/api'
import { format } from 'date-fns'

const authStore = useAuthStore()
const user = computed(() => authStore.user)

const submissionPeriod = ref(null)
const settings = ref({ main_vacation_days: 28, additional_vacation_days: 3 })
const vacationStats = ref({ main: 0, additional: 0 })
const pendingCount = ref(0)

const isPeriodActive = computed(() => {
  if (!submissionPeriod.value) return false
  const today = new Date()
  const start = new Date(submissionPeriod.value.start_date)
  const end = new Date(submissionPeriod.value.end_date)
  return today >= start && today <= end
})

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

const formatDate = (dateString) => {
  if (!dateString) return ''
  return format(new Date(dateString), 'dd.MM.yyyy')
}

onMounted(async () => {
  try {
    // Загружаем период подачи заявок
    const periods = await api.get('/admin/submission-periods')
    if (periods.data.length > 0) {
      submissionPeriod.value = periods.data.find(p => p.is_active) || periods.data[0]
    }
    
    // Загружаем настройки
    const settingsRes = await api.get('/admin/vacation-settings')
    settings.value = settingsRes.data
    
    // Загружаем статистику отпусков (для сотрудника)
    if (user.value?.role === 'employee') {
      const year = new Date().getFullYear() + 1
      const vacations = await api.get(`/vacations?year=${year}`)
      vacationStats.value = {
        main: vacations.data.filter(v => v.vacation_type === 'main').reduce((sum, v) => sum + v.days_count, 0),
        additional: vacations.data.filter(v => v.vacation_type === 'additional').reduce((sum, v) => sum + v.days_count, 0)
      }
    }
    
    // Загружаем количество ожидающих согласования
    if (['department_head', 'management_head', 'hr'].includes(user.value?.role)) {
      const approvals = await api.get('/approvals/pending')
      pendingCount.value = approvals.data.length
    }
  } catch (error) {
    console.error('Error loading dashboard data:', error)
  }
})
</script>

<style scoped>
.dashboard-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
  gap: 20px;
  margin-top: 20px;
}

.card h2 {
  margin-bottom: 15px;
  color: #2c3e50;
}

.card h3 {
  margin-bottom: 15px;
  color: #34495e;
  font-size: 18px;
}

.card p {
  margin-bottom: 10px;
  line-height: 1.6;
}
</style>
