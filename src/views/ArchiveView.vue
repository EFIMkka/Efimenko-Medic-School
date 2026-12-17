<script setup>
import { computed, onMounted, ref } from 'vue'
import { RouterLink } from 'vue-router'
import { api } from '../api'

const search = ref('')
const selectedTopic = ref('')
const tasks = ref([])
const loading = ref(true)
const error = ref('')
const topics = computed(() => [...new Set(tasks.value.map((task) => task.topic))])

const filteredTasks = computed(() => {
  const query = search.value.trim().toLocaleLowerCase('ru')
  return tasks.value.filter((task) => {
    const matchesQuery =
      !query ||
      [task.id, task.title, task.topic].some((value) =>
        String(value).toLocaleLowerCase('ru').includes(query),
      )
    return matchesQuery && (!selectedTopic.value || task.topic === selectedTopic.value)
  })
})

onMounted(async () => {
  try {
    tasks.value = await api.tasks()
  } catch (requestError) {
    error.value = requestError.message
  } finally {
    loading.value = false
  }
})
</script>

<template>
  <section class="page">
    <header class="page-heading">
      <h1>Архив задач</h1>
      <p class="page-description">
        Просматривайте задания и выбирайте тему для тренировки.
      </p>
    </header>

    <div class="table-tools">
      <label class="search-field">
        <span class="sr-only">Поиск задач</span>
        <svg viewBox="0 0 24 24" aria-hidden="true">
          <circle cx="10.8" cy="10.8" r="6.8"></circle>
          <path d="m16 16 5 5"></path>
        </svg>
        <input v-model="search" type="search" placeholder="Поиск" />
      </label>
      <label class="select-field">
        <span class="sr-only">Фильтр по теме</span>
        <select v-model="selectedTopic">
          <option value="">Все темы</option>
          <option v-for="topic in topics" :key="topic" :value="topic">{{ topic }}</option>
        </select>
      </label>
    </div>

    <p v-if="error" class="form-error" role="alert">{{ error }}</p>
    <p v-if="loading" class="table-caption">Загрузка задач…</p>
    <div class="table-scroll">
      <table class="data-table archive-table">
        <thead>
          <tr>
            <th>Решено</th>
            <th>ID</th>
            <th>Название задачи</th>
            <th>Тема</th>
            <th>Разбор</th>
            <th>Сложность</th>
            <th>Решаемость</th>
            <th>Принято</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="task in filteredTasks" :key="task.id">
            <td>{{ task.solved ? 'Да' : 'Нет' }}</td>
            <td>{{ task.id }}</td>
            <td>
              <RouterLink class="table-link" :to="{ name: 'task', params: { taskId: task.id } }">
                {{ task.title }}
              </RouterLink>
            </td>
            <td>{{ task.topic }}</td>
            <td>{{ task.has_explanation ? 'Есть' : 'Нет' }}</td>
            <td>{{ task.difficulty }}%</td>
            <td>{{ task.solvability }}%</td>
            <td>{{ task.accepted }}</td>
          </tr>
          <tr v-if="filteredTasks.length === 0">
            <td class="empty-state" colspan="8">По вашему запросу ничего не найдено.</td>
          </tr>
        </tbody>
      </table>
    </div>
    <p class="table-caption">Показано задач: {{ filteredTasks.length }}</p>
  </section>
</template>
