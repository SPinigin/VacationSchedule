<template>
  <div class="container">
    <h1>Согласования</h1>
    
    <div class="card" v-if="pendingApprovals.length === 0">
      <p>Нет отпусков, ожидающих согласования</p>
    </div>
    
    <div v-for="approval in pendingApprovals" :key="approval.id" class="card">
      <h3>Отпуск сотрудника: {{ approval.vacation.employee.full_name }}</h3>
      <div class="approval-details">
        <p><strong>Тип:</strong> {{ approval.vacation.vacation_type === 'main' ? 'Основной' : 'Дополнительный' }}</p>
        <p><strong>Период:</strong> {{ formatDate(approval.vacation.start_date) }} - {{ formatDate(approval.vacation.end_date) }}</p>
        <p><strong>Количество дней:</strong> {{ approval.vacation.days_count }}</p>
        <p><strong>Уровень согласования:</strong> {{ getLevelName(approval.level) }}</p>
      </div>
      
      <div class="approval-actions">
        <div class="form-group">
          <label>Комментарий (необязательно)</label>
          <textarea v-model="approval.comment" rows="3"></textarea>
        </div>
        <div class="action-buttons">
          <button 
            @click="approveVacation(approval.vacation.id, 'approved', approval.comment)" 
            class="btn btn-success"
          >
            Согласовать
          </button>
          <button 
            @click="approveVacation(approval.vacation.id, 'rejected', approval.comment)" 
            class="btn btn-danger"
          >
            Отклонить
          </button>
        </div>
      </div>
    </div>
    
    <div v-if="error" class="alert alert-error">{{ error }}</div>
    <div v-if="success" class="alert alert-success">{{ success }}</div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import api from '../services/api'
import { format } from 'date-fns'

const pendingApprovals = ref([])
const error = ref('')
const success = ref('')

const formatDate = (dateString) => {
  if (!dateString) return ''
  return format(new Date(dateString), 'dd.MM.yyyy')
}

const getLevelName = (level) => {
  const levels = {
    1: 'Начальник отдела',
    2: 'Начальник управления',
    3: 'HR'
  }
  return levels[level] || `Уровень ${level}`
}

const loadPendingApprovals = async () => {
  try {
    const response = await api.get('/approvals/pending')
    pendingApprovals.value = response.data.map(a => ({
      ...a,
      comment: ''
    }))
  } catch (err) {
    console.error('Error loading approvals:', err)
    error.value = 'Ошибка при загрузке согласований'
  }
}

const approveVacation = async (vacationId, status, comment) => {
  error.value = ''
  success.value = ''
  
  try {
    await api.post(`/approvals/${vacationId}/approve`, {
      status: status,
      comment: comment || null
    })
    success.value = status === 'approved' ? 'Отпуск согласован' : 'Отпуск отклонен'
    await loadPendingApprovals()
  } catch (err) {
    error.value = err.response?.data?.detail || 'Ошибка при согласовании'
  }
}

onMounted(() => {
  loadPendingApprovals()
})
</script>

<style scoped>
.approval-details {
  background-color: #f8f9fa;
  padding: 15px;
  border-radius: 4px;
  margin-bottom: 15px;
}

.approval-details p {
  margin-bottom: 8px;
}

.approval-actions {
  margin-top: 20px;
}

.action-buttons {
  display: flex;
  gap: 10px;
  margin-top: 15px;
}
</style>
