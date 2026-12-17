<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { api } from '../api'

const props = defineProps({ currentUser: { type: Object, default: null } })

const activeTab = ref('tasks')
const tasks = ref([])
const users = ref([])
const topics = ref([])
const loading = ref(true)
const busy = ref(false)
const error = ref('')
const feedback = ref('')
const editingTaskId = ref(null)
const taskForm = reactive({
  title: '',
  topic: 'Общая медицина',
  description: '',
  options: 'Вариант 1\nВариант 2\nВариант 3\nВариант 4',
  correctAnswer: '0',
  explanation: '',
  difficulty: 1,
  solvability: 50,
})
const adminForm = reactive({ username: '', full_name: '', password: '' })
const filteredUsers = computed(() => users.value)

async function loadData() {
  if (!props.currentUser?.is_admin) {
    loading.value = false
    return
  }
  loading.value = true
  error.value = ''
  try {
    const [taskData, userData, topicData] = await Promise.all([
      api.adminTasks(),
      api.adminUsers(),
      api.adminTopics(),
    ])
    tasks.value = taskData
    users.value = userData
    topics.value = topicData
  } catch (requestError) {
    error.value = requestError.message
  } finally {
    loading.value = false
  }
}

function resetTaskForm() {
  editingTaskId.value = null
  Object.assign(taskForm, {
    title: '',
    topic: 'Общая медицина',
    description: '',
    options: 'Вариант 1\nВариант 2\nВариант 3\nВариант 4',
    correctAnswer: '0',
    explanation: '',
    difficulty: 1,
    solvability: 50,
  })
}

function editTask(task) {
  editingTaskId.value = task.id
  Object.assign(taskForm, {
    title: task.title,
    topic: task.topic,
    description: task.description,
    options: task.options.join('\n'),
    correctAnswer: String(task.correct_answer),
    explanation: task.explanation,
    difficulty: task.difficulty,
    solvability: task.solvability,
  })
  activeTab.value = 'tasks'
  window.scrollTo({ top: 0, behavior: 'smooth' })
}

function normalizedTask() {
  const options = taskForm.options
    .split(/\r?\n/)
    .map((option) => option.trim())
    .filter(Boolean)
  const correctAnswer = Number(taskForm.correctAnswer)
  if (options.length < 2 || options.length > 8) {
    throw new Error('Для задачи нужно от 2 до 8 вариантов ответа.')
  }
  if (!Number.isInteger(correctAnswer) || correctAnswer < 0 || correctAnswer >= options.length) {
    throw new Error('Индекс правильного ответа должен указывать на вариант из списка.')
  }
  return {
    title: taskForm.title,
    topic: taskForm.topic,
    description: taskForm.description,
    options,
    correct_answer: correctAnswer,
    explanation: taskForm.explanation,
    difficulty: Number(taskForm.difficulty),
    solvability: Number(taskForm.solvability),
  }
}

async function saveTask() {
  error.value = ''
  feedback.value = ''
  busy.value = true
  try {
    const task = normalizedTask()
    if (editingTaskId.value) {
      await api.updateTask(editingTaskId.value, task)
      feedback.value = 'Задача обновлена.'
    } else {
      await api.createTask(task)
      feedback.value = 'Задача добавлена.'
    }
    resetTaskForm()
    await loadData()
  } catch (requestError) {
    error.value = requestError.message
  } finally {
    busy.value = false
  }
}

async function removeTask(task) {
  if (!window.confirm(`Удалить задачу «${task.title}» и её отправленные ответы?`)) return
  error.value = ''
  try {
    await api.deleteTask(task.id)
    feedback.value = 'Задача удалена.'
    await loadData()
  } catch (requestError) {
    error.value = requestError.message
  }
}

async function createAdmin() {
  error.value = ''
  try {
    await api.createAdmin(adminForm)
    Object.assign(adminForm, { username: '', full_name: '', password: '' })
    feedback.value = 'Администратор зарегистрирован.'
    await loadData()
  } catch (requestError) {
    error.value = requestError.message
  }
}

async function removeUser(user) {
  if (!window.confirm(`Удалить учётную запись ${user.username}?`)) return
  error.value = ''
  try {
    await api.deleteUser(user.id)
    feedback.value = 'Учётная запись удалена.'
    await loadData()
  } catch (requestError) {
    error.value = requestError.message
  }
}

async function removeTopic(topic) {
  if (!window.confirm(`Удалить тему «${topic.title}» и все комментарии?`)) return
  error.value = ''
  try {
    await api.deleteTopic(topic.id)
    feedback.value = 'Тема и её комментарии удалены.'
    await loadData()
  } catch (requestError) {
    error.value = requestError.message
  }
}

async function removeComment(comment) {
  if (!window.confirm('Удалить этот комментарий?')) return
  error.value = ''
  try {
    await api.deleteComment(comment.id)
    feedback.value = 'Комментарий удалён.'
    await loadData()
  } catch (requestError) {
    error.value = requestError.message
  }
}

onMounted(loadData)
</script>

<template>
  <section class="page admin-page">
    <header class="page-heading">
      <h1>Панель администратора</h1>
      <p class="page-description">Управление задачами, пользователями и форумом.</p>
    </header>

    <p v-if="!currentUser?.is_admin" class="info-panel">
      Панель доступна только администраторам. Войдите в аккаунт администратора.
    </p>
    <template v-else>
      <p v-if="error" class="form-error" role="alert">{{ error }}</p>
      <p v-if="feedback" class="inline-feedback" role="status">{{ feedback }}</p>

      <div class="admin-tabs" role="tablist" aria-label="Разделы панели администратора">
        <button
          v-for="tab in [
            { id: 'tasks', label: 'Задачи' },
            { id: 'users', label: 'Пользователи' },
            { id: 'forum', label: 'Форум' },
          ]"
          :key="tab.id"
          class="admin-tab"
          :class="{ 'admin-tab-active': activeTab === tab.id }"
          type="button"
          role="tab"
          :aria-selected="activeTab === tab.id"
          @click="activeTab = tab.id"
        >{{ tab.label }}</button>
      </div>

      <p v-if="loading" class="table-caption">Загрузка данных…</p>

      <template v-else-if="activeTab === 'tasks'">
        <form class="admin-form" @submit.prevent="saveTask">
          <div class="admin-form-heading">
            <h2>{{ editingTaskId ? `Редактирование задачи №${editingTaskId}` : 'Новая задача' }}</h2>
            <button v-if="editingTaskId" class="button button-outline" type="button" @click="resetTaskForm">
              Отмена
            </button>
          </div>
          <label>Название<input v-model="taskForm.title" maxlength="180" required /></label>
          <label>Тема<input v-model="taskForm.topic" maxlength="100" required /></label>
          <label>Условие<textarea v-model="taskForm.description" rows="4" required /></label>
          <label>Варианты ответа (каждый с новой строки)<textarea v-model="taskForm.options" rows="4" required /></label>
          <div class="admin-form-grid">
            <label>Номер правильного варианта (с нуля)<input v-model="taskForm.correctAnswer" type="number" min="0" max="7" required /></label>
            <label>Сложность, %<input v-model="taskForm.difficulty" type="number" min="1" max="100" required /></label>
            <label>Решаемость, %<input v-model="taskForm.solvability" type="number" min="0" max="100" required /></label>
          </div>
          <label>Разбор<textarea v-model="taskForm.explanation" rows="3" /></label>
          <button class="button button-primary" type="submit" :disabled="busy">
            {{ busy ? 'Сохранение…' : editingTaskId ? 'Сохранить задачу' : 'Добавить задачу' }}
          </button>
        </form>

        <div class="admin-record-list">
          <article v-for="task in tasks" :key="task.id" class="admin-record">
            <div class="admin-record-copy">
              <strong>№{{ task.id }} · {{ task.title }}</strong>
              <span>{{ task.topic }} · {{ task.accepted }} принятых ответов</span>
            </div>
            <div class="admin-record-actions">
              <button class="button button-outline" type="button" @click="editTask(task)">Изменить</button>
              <button class="button button-danger" type="button" @click="removeTask(task)">Удалить</button>
            </div>
          </article>
        </div>
      </template>

      <template v-else-if="activeTab === 'users'">
        <form class="admin-form compact-admin-form" @submit.prevent="createAdmin">
          <h2>Зарегистрировать администратора</h2>
          <div class="admin-form-grid">
            <label>Логин<input v-model="adminForm.username" minlength="3" maxlength="32" required /></label>
            <label>Имя<input v-model="adminForm.full_name" maxlength="120" required /></label>
            <label>Пароль<input v-model="adminForm.password" minlength="12" maxlength="128" type="password" required /></label>
          </div>
          <button class="button button-primary" type="submit">Создать администратора</button>
        </form>
        <div class="admin-record-list">
          <article v-for="user in filteredUsers" :key="user.id" class="admin-record">
            <div class="admin-record-copy">
              <strong>{{ user.full_name }} <span v-if="user.is_admin" class="admin-badge">Администратор</span></strong>
              <span>@{{ user.username }}</span>
            </div>
            <button class="button button-danger" type="button" @click="removeUser(user)">Удалить</button>
          </article>
        </div>
      </template>

      <template v-else>
        <div class="admin-record-list">
          <article v-for="topic in topics" :key="topic.id" class="admin-forum-topic">
            <div class="admin-record">
              <div class="admin-record-copy">
                <strong>{{ topic.title }}</strong>
                <span>{{ topic.author.full_name }} · {{ topic.comments.length }} комментариев</span>
              </div>
              <button class="button button-danger" type="button" @click="removeTopic(topic)">Удалить тему</button>
            </div>
            <div v-for="comment in topic.comments" :key="comment.id" class="admin-record admin-comment">
              <div class="admin-record-copy">
                <strong>{{ comment.author.full_name }}</strong>
                <span>{{ comment.body }}</span>
              </div>
              <button class="button button-danger" type="button" @click="removeComment(comment)">Удалить комментарий</button>
            </div>
          </article>
          <p v-if="topics.length === 0" class="empty-card">Тем пока нет.</p>
        </div>
      </template>
    </template>
  </section>
</template>
