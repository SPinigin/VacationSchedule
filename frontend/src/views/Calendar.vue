<template>
  <div class="container">
    <h1>Календарь отпусков</h1>
    
    <div class="card">
      <div class="calendar-controls">
        <div class="form-group">
          <label>Год:</label>
          <select v-model="year" @change="loadCalendar">
            <option :value="currentYear + 1">{{ currentYear + 1 }}</option>
          </select>
        </div>
        <div class="form-group">
          <label>Представление:</label>
          <select v-model="view" @change="loadCalendar">
            <option value="company">По компании</option>
            <option value="management">По управлениям</option>
            <option value="department">По отделам</option>
          </select>
        </div>
        <div class="form-group" v-if="view === 'management'">
          <label>Управление:</label>
          <select v-model="selectedManagementId" @change="loadCalendar">
            <option value="">Все управления</option>
            <option v-for="mgmt in managements" :key="mgmt.id" :value="mgmt.id">
              {{ mgmt.name }}
            </option>
          </select>
        </div>
        <div class="form-group" v-if="view === 'department'">
          <label>Отдел:</label>
          <select v-model="selectedDepartmentId" @change="loadCalendar">
            <option value="">Все отделы</option>
            <option v-for="dept in departments" :key="dept.id" :value="dept.id">
              {{ dept.name }}
            </option>
          </select>
        </div>
        <div class="form-group">
          <button @click="exportToExcel" class="btn btn-success">Выгрузить в Excel</button>
        </div>
      </div>
    </div>
    
    <div class="card">
      <table class="table">
        <thead>
          <tr>
            <th>Сотрудник</th>
            <th>Управление</th>
            <th>Отдел</th>
            <th>Тип</th>
            <th>Дата начала</th>
            <th>Дата окончания</th>
            <th>Дней</th>
            <th>Статус</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="item in calendarItems" :key="item.id">
            <td>{{ item.employee_name }}</td>
            <td>{{ item.management_name || '-' }}</td>
            <td>{{ item.department_name || '-' }}</td>
            <td>{{ item.vacation_type === 'main' ? 'Основной' : 'Дополнительный' }}</td>
            <td>{{ formatDate(item.start_date) }}</td>
            <td>{{ formatDate(item.end_date) }}</td>
            <td>{{ item.days_count }}</td>
            <td>
              <span :class="['badge', getStatusClass(item.status)]">
                {{ getStatusText(item.status) }}
              </span>
            </td>
          </tr>
          <tr v-if="calendarItems.length === 0">
            <td colspan="8" style="text-align: center;">Нет данных</td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import api from '../services/api'
import { format } from 'date-fns'
import { useAuthStore } from '../stores/auth'

const authStore = useAuthStore()
const currentYear = new Date().getFullYear()

const year = ref(currentYear + 1)
const view = ref('company')
const selectedManagementId = ref('')
const selectedDepartmentId = ref('')

const calendarItems = ref([])
const managements = ref([])
const departments = ref([])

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

const loadCalendar = async () => {
  try {
    let url = `/vacations/calendar?year=${year.value}`
    if (view.value === 'management' && selectedManagementId.value) {
      url += `&management_id=${selectedManagementId.value}`
    } else if (view.value === 'department' && selectedDepartmentId.value) {
      url += `&department_id=${selectedDepartmentId.value}`
    }
    
    const response = await api.get(url)
    calendarItems.value = response.data
  } catch (err) {
    console.error('Error loading calendar:', err)
  }
}

const loadManagements = async () => {
  try {
    const response = await api.get('/departments/managements')
    managements.value = response.data
  } catch (err) {
    console.error('Error loading managements:', err)
  }
}

const loadDepartments = async () => {
  try {
    const response = await api.get('/departments')
    departments.value = response.data
  } catch (err) {
    console.error('Error loading departments:', err)
  }
}

const exportToExcel = async () => {
  try {
    let url = `/export/excel?year=${year.value}`
    if (selectedManagementId.value) {
      url += `&management_id=${selectedManagementId.value}`
    }
    if (selectedDepartmentId.value) {
      url += `&department_id=${selectedDepartmentId.value}`
    }
    
    const response = await api.get(url, { responseType: 'blob' })
    const blob = new Blob([response.data], { 
      type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' 
    })
    const url_blob = window.URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url_blob
    link.download = `vacations_${year.value}.xlsx`
    link.click()
    window.URL.revokeObjectURL(url_blob)
  } catch (err) {
    console.error('Error exporting to Excel:', err)
    alert('Ошибка при выгрузке в Excel')
  }
}

onMounted(async () => {
  await loadManagements()
  await loadDepartments()
  await loadCalendar()
})
</script>

<style scoped>
.calendar-controls {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: 15px;
  align-items: end;
}
</style>
