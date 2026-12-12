<script setup>
import { computed, ref } from 'vue'
import { systemSubmissions } from '../data/mockData'

const search = ref('')
const selectedStatus = ref('')
const statuses = ['Принято', 'Неверный ответ']

const filteredSubmissions = computed(() => {
  const query = search.value.trim().toLocaleLowerCase('ru')
  return systemSubmissions.filter((submission) => {
    const matchesQuery = !query || [
      submission.id,
      submission.taskId,
      submission.author,
      submission.status,
    ].some((value) => String(value).toLocaleLowerCase('ru').includes(query))
    return matchesQuery && (!selectedStatus.value || submission.status === selectedStatus.value)
  })
})
</script>

<template>
  <section class="page">
    <header class="page-heading">
      <h1>Состояние системы</h1>
      <p class="page-description">
        История отправленных ответов и их демонстрационный статус.
      </p>
    </header>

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
            <th>Автор решения</th>
            <th>Статус ответа</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="submission in filteredSubmissions" :key="submission.id">
            <td>{{ submission.id }}</td>
            <td>{{ submission.date }}</td>
            <td>{{ submission.taskId }}</td>
            <td>{{ submission.author }}</td>
            <td>
              <span
                class="status-pill"
                :class="submission.status === 'Принято' ? 'status-accepted' : 'status-rejected'"
              >{{ submission.status }}</span>
            </td>
          </tr>
          <tr v-if="filteredSubmissions.length === 0">
            <td class="empty-state" colspan="5">По вашему запросу ничего не найдено.</td>
          </tr>
        </tbody>
      </table>
    </div>
    <p class="table-caption">Показано ответов: {{ filteredSubmissions.length }}</p>
  </section>
</template>
