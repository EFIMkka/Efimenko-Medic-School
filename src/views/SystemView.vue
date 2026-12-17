<script setup>
import { computed, ref, watch } from 'vue'
import { api } from '../api'

defineEmits(['sign-in'])
const props = defineProps({ currentUser: { type: Object, default: null } })

const search = ref('')
const selectedStatus = ref('')
const submissions = ref([])
const loading = ref(false)
const error = ref('')
const statuses = ['Принято', 'Неверный ответ']

const filteredSubmissions = computed(() => {
  const query = search.value.trim().toLocaleLowerCase('ru')
  return submissions.value.filter((submission) => {
    const matchesQuery =
      !query ||
      [submission.id, submission.task_id, submission.task_title, submission.status].some((value) =>
        String(value).toLocaleLowerCase('ru').includes(query),
      )
    return matchesQuery && (!selectedStatus.value || submission.status === selectedStatus.value)
  })
})

function formatDate(value) {
  return new Date(value).toLocaleString('ru-RU')
}

watch(
  () => props.currentUser?.id,
  async (accountId) => {
    if (!accountId) {
      submissions.value = []
      return
    }
    loading.value = true
    error.value = ''
    try {
      submissions.value = (await api.profileSubmissions()).map((submission) => ({
        ...submission,
        status: submission.is_correct ? 'Принято' : 'Неверный ответ',
      }))
    } catch (requestError) {
      error.value = requestError.message
    } finally {
      loading.value = false
    }
  },
  { immediate: true },
)
</script>

<template>
  <section class="page">
    <header class="page-heading">
      <h1>Состояние системы</h1>
      <p class="page-description">История отправленных ответов и их статус.</p>
    </header>

    <div v-if="!currentUser" class="info-panel">
      <p>Войдите в аккаунт, чтобы посмотреть свои ответы.</p>
      <button class="button button-primary" type="button" @click="$emit('sign-in')">Войти</button>
    </div>
    <template v-else>
      <p v-if="error" class="form-error" role="alert">{{ error }}</p>
      <p v-if="loading" class="table-caption">Загрузка отправленных ответов…</p>
      <div class="table-tools">
        <label class="search-field">
          <span class="sr-only">Поиск по ответам</span>
          <svg viewBox="0 0 24 24" aria-hidden="true">
            <circle cx="10.8" cy="10.8" r="6.8"></circle>
            <path d="m16 16 5 5"></path>
          </svg>
          <input v-model="search" type="search" placeholder="Поиск" />
        </label>
        <label class="select-field">
          <span class="sr-only">Фильтр по статусу</span>
          <select v-model="selectedStatus">
            <option value="">Все статусы</option>
            <option v-for="status in statuses" :key="status" :value="status">{{ status }}</option>
          </select>
        </label>
      </div>

      <div class="table-scroll">
        <table class="data-table system-table">
          <thead>
            <tr>
              <th>ID</th>
              <th>Дата</th>
              <th>№ задачи</th>
              <th>Задача</th>
              <th>Статус ответа</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="submission in filteredSubmissions" :key="submission.id">
              <td>{{ submission.id }}</td>
              <td>{{ formatDate(submission.submitted_at) }}</td>
              <td>{{ submission.task_id }}</td>
              <td>{{ submission.task_title }}</td>
              <td>
                <span
                  class="status-pill"
                  :class="submission.is_correct ? 'status-accepted' : 'status-rejected'"
                >{{ submission.status }}</span>
              </td>
            </tr>
            <tr v-if="!loading && filteredSubmissions.length === 0">
              <td class="empty-state" colspan="5">Отправленных ответов пока нет.</td>
            </tr>
          </tbody>
        </table>
      </div>
      <p class="table-caption">Показано ответов: {{ filteredSubmissions.length }}</p>
    </template>
  </section>
</template>
