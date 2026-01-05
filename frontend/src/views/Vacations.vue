<template>
  <div class="container">
    <h1>Мои отпуска</h1>
    
    <div class="card">
      <h2>Создать отпуск</h2>
      <form @submit.prevent="createVacation">
        <div class="form-row">
          <div class="form-group">
            <label>Год</label>
            <select v-model="newVacation.year" required>
              <option :value="currentYear + 1">{{ currentYear + 1 }}</option>
            </select>
          </div>
          <div class="form-group">
            <label>Тип отпуска</label>
            <select v-model="newVacation.vacation_type" required>
              <option value="main">Основной</option>
              <option value="additional">Дополнительный</option>
            </select>
          </div>
        </div>
        <div class="form-row">
          <div class="form-group">
            <label>Дата начала</label>
            <input type="date" v-model="newVacation.start_date" required />
          </div>
          <div class="form-group">
            <label>Дата окончания</label>
            <input type="date" v-model="newVacation.end_date" required />
          </div>
          <div class="form-group">
            <label>Количество дней</label>
            <input type="number" v-model="newVacation.days_count" required min="1" />
          </div>
        </div>
        <div v-if="error" class="alert alert-error">{{ error }}</div>
        <div v-if="success" class="alert alert-success">{{ success }}</div>
        <button type="submit" class="btn btn-primary">Создать</button>
      </form>
    </div>
    
    <div class="card">
      <h2>Список отпусков</h2>
      <div class="filter-group">
        <label>Год:</label>
        <select v-model="filterYear" @change="loadVacations">
          <option :value="currentYear + 1">{{ currentYear + 1 }}</option>
        </select>
      </div>
      
      <table class="table">
        <thead>
          <tr>
            <th>Тип</th>
            <th>Дата начала</th>
            <th>Дата окончания</th>
            <th>Дней</th>
            <th>Статус</th>
            <th>Действия</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="vacation in vacations" :key="vacation.id">
            <td>{{ vacation.vacation_type === 'main' ? 'Основной' : 'Дополнительный' }}</td>
            <td>{{ formatDate(vacation.start_date) }}</td>
            <td>{{ formatDate(vacation.end_date) }}</td>
            <td>{{ vacation.days_count }}</td>
            <td>
              <span :class="['badge', getStatusClass(vacation.status)]">
                {{ getStatusText(vacation.status) }}
              </span>
            </td>
            <td>
              <button 
                @click="submitVacation(vacation.id)" 
                class="btn btn-success btn-sm"
                :disabled="vacation.status !== 'not_submitted' || !canEdit"
                v-if="vacation.status === 'not_submitted'"
              >
                Отправить на согласование
              </button>
              <button 
                @click="deleteVacation(vacation.id)" 
                class="btn btn-danger btn-sm"
                :disabled="!canEdit || vacation.status !== 'not_submitted'"
              >
                Удалить
              </button>
            </td>
          </tr>
          <tr v-if="vacations.length === 0">
            <td colspan="6" style="text-align: center;">Нет отпусков</td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import api from '../services/api'
import { format } from 'date-fns'

const currentYear = new Date().getFullYear()
const filterYear = ref(currentYear + 1)

const vacations = ref([])
const newVacation = ref({
  year: currentYear + 1,
  vacation_type: 'main',
  start_date: '',
  end_date: '',
  days_count: 0
})
const error = ref('')
const success = ref('')
const canEdit = ref(true)

const formatDate = (dateString) => {
  if (!dateString) return ''
  return format(new Date(dateString), 'dd.MM.yyyy')
}

const getStatusText = (status) => {
  const statuses = {
    'not_submitted': 'Не отправлен',
    'pending': 'На согласовании',
    'approved': 'Согласован',
    'rejected': 'Отклонен'
  }
  return statuses[status] || status
}

const getStatusClass = (status) => {
  const classes = {
    'not_submitted': 'badge-info',
    'pending': 'badge-warning',
    'approved': 'badge-success',
    'rejected': 'badge-danger'
  }
  return classes[status] || 'badge-info'
}

const loadVacations = async () => {
  try {
    const response = await api.get(`/vacations?year=${filterYear.value}`)
    const vacationsWithStatus = await Promise.all(
      response.data.map(async (v) => {
        const status = await getVacationStatus(v)
        return { ...v, status }
      })
    )
    vacations.value = vacationsWithStatus
  } catch (err) {
    console.error('Error loading vacations:', err)
  }
}

const getVacationStatus = async (vacation) => {
  try {
    const response = await api.get(`/approvals/${vacation.id}`)
    const approvals = response.data
    if (approvals.length === 0) return 'not_submitted'
    if (approvals.some(a => a.status === 'rejected')) return 'rejected'
    if (approvals.some(a => a.status === 'pending')) return 'pending'
    return 'approved'
  } catch {
    return 'not_submitted'
  }
}

const createVacation = async () => {
  error.value = ''
  success.value = ''
  
  try {
    await api.post('/vacations', newVacation.value)
    success.value = 'Отпуск успешно создан'
    newVacation.value = {
      year: currentYear + 1,
      vacation_type: 'main',
      start_date: '',
      end_date: '',
      days_count: 0
    }
    await loadVacations()
  } catch (err) {
    error.value = err.response?.data?.detail || 'Ошибка при создании отпуска'
  }
}

const submitVacation = async (id) => {
  if (!confirm('Отправить отпуск на согласование?')) return
  
  try {
    await api.post(`/vacations/${id}/submit`)
    success.value = 'Отпуск отправлен на согласование'
    await loadVacations()
  } catch (err) {
    error.value = err.response?.data?.detail || 'Ошибка при отправке на согласование'
  }
}

const deleteVacation = async (id) => {
  if (!confirm('Вы уверены, что хотите удалить этот отпуск?')) return
  
  try {
    await api.delete(`/vacations/${id}`)
    await loadVacations()
  } catch (err) {
    error.value = err.response?.data?.detail || 'Ошибка при удалении отпуска'
  }
}

onMounted(async () => {
  await loadVacations()
  // Проверяем, можно ли редактировать (период подачи заявок)
  try {
    const periods = await api.get('/admin/submission-periods')
    const activePeriod = periods.data.find(p => p.is_active && p.year === filterYear.value)
    if (activePeriod) {
      const today = new Date()
      const start = new Date(activePeriod.start_date)
      const end = new Date(activePeriod.end_date)
      canEdit.value = today >= start && today <= end
    } else {
      canEdit.value = false
    }
  } catch {
    canEdit.value = false
  }
})
</script>

<style scoped>
.form-row {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: 15px;
  margin-bottom: 15px;
}

.filter-group {
  margin-bottom: 20px;
  display: flex;
  align-items: center;
  gap: 10px;
}

.btn-sm {
  padding: 5px 10px;
  font-size: 12px;
}
</style>
