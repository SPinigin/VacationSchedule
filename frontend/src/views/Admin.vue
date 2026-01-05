<template>
  <div class="container">
    <h1>Администрирование</h1>
    
    <div class="admin-tabs">
      <button 
        @click="activeTab = 'periods'" 
        :class="['tab-btn', { active: activeTab === 'periods' }]"
      >
        Периоды подачи заявок
      </button>
      <button 
        @click="activeTab = 'settings'" 
        :class="['tab-btn', { active: activeTab === 'settings' }]"
      >
        Настройки отпусков
      </button>
      <button 
        @click="activeTab = 'users'" 
        :class="['tab-btn', { active: activeTab === 'users' }]"
        v-if="user?.role === 'admin'"
      >
        Пользователи
      </button>
    </div>
    
    <!-- Периоды подачи заявок -->
    <div v-if="activeTab === 'periods'" class="card">
      <h2>Периоды подачи заявок</h2>
      <form @submit.prevent="createPeriod">
        <div class="form-row">
          <div class="form-group">
            <label>Год</label>
            <input type="number" v-model="newPeriod.year" required min="2024" />
          </div>
          <div class="form-group">
            <label>Дата начала</label>
            <input type="date" v-model="newPeriod.start_date" required />
          </div>
          <div class="form-group">
            <label>Дата окончания</label>
            <input type="date" v-model="newPeriod.end_date" required />
          </div>
        </div>
        <button type="submit" class="btn btn-primary">Создать период</button>
      </form>
      
      <table class="table">
        <thead>
          <tr>
            <th>Год</th>
            <th>Начало</th>
            <th>Окончание</th>
            <th>Статус</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="period in periods" :key="period.id">
            <td>{{ period.year }}</td>
            <td>{{ formatDate(period.start_date) }}</td>
            <td>{{ formatDate(period.end_date) }}</td>
            <td>
              <span :class="['badge', period.is_active ? 'badge-success' : 'badge-secondary']">
                {{ period.is_active ? 'Активен' : 'Неактивен' }}
              </span>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
    
    <!-- Настройки отпусков -->
    <div v-if="activeTab === 'settings'" class="card">
      <h2>Настройки отпусков</h2>
      <form @submit.prevent="updateSettings">
        <div class="form-row">
          <div class="form-group">
            <label>Основной отпуск (дней)</label>
            <input type="number" v-model="settings.main_vacation_days" required min="1" />
          </div>
          <div class="form-group">
            <label>Дополнительный отпуск (дней)</label>
            <input type="number" v-model="settings.additional_vacation_days" required min="0" />
          </div>
        </div>
        <div v-if="settingsError" class="alert alert-error">{{ settingsError }}</div>
        <div v-if="settingsSuccess" class="alert alert-success">{{ settingsSuccess }}</div>
        <button type="submit" class="btn btn-primary">Сохранить</button>
      </form>
    </div>
    
    <!-- Пользователи -->
    <div v-if="activeTab === 'users' && user?.role === 'admin'" class="card">
      <h2>Пользователи</h2>
      <table class="table">
        <thead>
          <tr>
            <th>Email</th>
            <th>ФИО</th>
            <th>Роль</th>
            <th>Отдел</th>
            <th>Статус</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="usr in users" :key="usr.id">
            <td>{{ usr.email }}</td>
            <td>{{ usr.full_name }}</td>
            <td>{{ getRoleName(usr.role) }}</td>
            <td>{{ usr.department_id || '-' }}</td>
            <td>
              <span :class="['badge', usr.is_active ? 'badge-success' : 'badge-danger']">
                {{ usr.is_active ? 'Активен' : 'Неактивен' }}
              </span>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, computed } from 'vue'
import { useAuthStore } from '../stores/auth'
import api from '../services/api'
import { format } from 'date-fns'

const authStore = useAuthStore()
const user = computed(() => authStore.user)

const activeTab = ref('periods')

const periods = ref([])
const newPeriod = ref({
  year: new Date().getFullYear() + 1,
  start_date: '',
  end_date: '',
  is_active: true
})

const settings = ref({
  main_vacation_days: 28,
  additional_vacation_days: 3
})
const settingsError = ref('')
const settingsSuccess = ref('')

const users = ref([])

const formatDate = (dateString) => {
  if (!dateString) return ''
  return format(new Date(dateString), 'dd.MM.yyyy')
}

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

const loadPeriods = async () => {
  try {
    const response = await api.get('/admin/submission-periods')
    periods.value = response.data
  } catch (err) {
    console.error('Error loading periods:', err)
  }
}

const createPeriod = async () => {
  try {
    await api.post('/admin/submission-periods', newPeriod.value)
    newPeriod.value = {
      year: new Date().getFullYear() + 1,
      start_date: '',
      end_date: '',
      is_active: true
    }
    await loadPeriods()
  } catch (err) {
    console.error('Error creating period:', err)
  }
}

const loadSettings = async () => {
  try {
    const response = await api.get('/admin/vacation-settings')
    settings.value = response.data
  } catch (err) {
    console.error('Error loading settings:', err)
  }
}

const updateSettings = async () => {
  settingsError.value = ''
  settingsSuccess.value = ''
  
  try {
    await api.put('/admin/vacation-settings', settings.value)
    settingsSuccess.value = 'Настройки успешно сохранены'
  } catch (err) {
    settingsError.value = err.response?.data?.detail || 'Ошибка при сохранении настроек'
  }
}

const loadUsers = async () => {
  try {
    const response = await api.get('/users')
    users.value = response.data
  } catch (err) {
    console.error('Error loading users:', err)
  }
}

onMounted(async () => {
  await loadPeriods()
  await loadSettings()
  if (user.value?.role === 'admin') {
    await loadUsers()
  }
})
</script>

<style scoped>
.admin-tabs {
  display: flex;
  gap: 10px;
  margin-bottom: 20px;
  border-bottom: 2px solid #ddd;
}

.tab-btn {
  padding: 10px 20px;
  border: none;
  background: none;
  cursor: pointer;
  border-bottom: 2px solid transparent;
  margin-bottom: -2px;
  transition: all 0.3s;
}

.tab-btn:hover {
  color: #007bff;
}

.tab-btn.active {
  color: #007bff;
  border-bottom-color: #007bff;
  font-weight: 600;
}
</style>
