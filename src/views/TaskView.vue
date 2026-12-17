<script setup>
import { computed, nextTick, onMounted, ref, watch } from 'vue'
import { RouterLink, useRoute } from 'vue-router'
import { api } from '../api'

const route = useRoute()
const props = defineProps({ currentUser: { type: Object, default: null } })
const emit = defineEmits(['sign-in'])

const task = ref(null)
const loading = ref(true)
const error = ref('')
const selectedOption = ref(null)
const response = ref('')
const responseEditor = ref(null)
const feedback = ref('')
const submitting = ref(false)
const taskId = computed(() => Number(route.params.taskId))

async function loadTask() {
  loading.value = true
  error.value = ''
  selectedOption.value = null
  feedback.value = ''
  try {
    task.value = await api.task(taskId.value)
  } catch (requestError) {
    error.value = requestError.message
  } finally {
    loading.value = false
  }
}

async function submitAnswer() {
  feedback.value = ''
  error.value = ''
  if (selectedOption.value === null) {
    error.value = 'Выберите вариант ответа.'
    return
  }
  if (!props.currentUser) {
    error.value = 'Войдите в аккаунт, чтобы отправить ответ.'
    emit('sign-in')
    return
  }
  submitting.value = true
  try {
    const result = await api.submitAnswer(taskId.value, selectedOption.value, response.value)
    feedback.value = result.message
    if (task.value) {
      task.value.solved = result.is_correct
      task.value.explanation = result.explanation
    }
  } catch (requestError) {
    error.value = requestError.message
  } finally {
    submitting.value = false
  }
}

async function wrapSelection(prefix, suffix = '') {
  const input = responseEditor.value
  if (!input) return
  const start = input.selectionStart
  const end = input.selectionEnd
  const selected = response.value.slice(start, end)
  const replacement = `${prefix}${selected}${suffix}`
  response.value = `${response.value.slice(0, start)}${replacement}${response.value.slice(end)}`
  await nextTick()
  input.focus()
  const selectionStart = start + prefix.length
  const selectionEnd = selected ? selectionStart + selected.length : selectionStart
  input.setSelectionRange(selectionStart, selectionEnd)
}

watch(taskId, loadTask)
onMounted(loadTask)
</script>

<template>
  <section class="page task-page">
    <header class="page-heading">
      <h1>Задача</h1>
    </header>
    <RouterLink class="button button-muted back-link" to="/archive">Вернуться</RouterLink>
    <p v-if="loading" class="table-caption">Загрузка задачи…</p>
    <p v-if="error" class="form-error" role="alert">{{ error }}</p>

    <article v-if="task" class="task-content">
      <div class="task-meta">
        <h2>{{ task.title }}</h2>
        <time>{{ task.topic }}</time>
      </div>
      <div class="prose task-description">
        <p>{{ task.description }}</p>
        <p v-if="task.explanation">
          После отправки ответа система покажет результат и пояснение к задаче.
        </p>
      </div>

      <fieldset class="answer-options">
        <legend class="sr-only">Выберите вариант ответа</legend>
        <label v-for="(option, index) in task.options" :key="`${index}-${option}`" class="answer-option">
          <input v-model="selectedOption" type="radio" :value="index" />
          <span>{{ option }}</span>
        </label>
      </fieldset>

      <form class="answer-editor" @submit.prevent="submitAnswer">
        <div class="editor-toolbar" aria-label="Инструменты форматирования">
          <button type="button" aria-label="Полужирный" @click="wrapSelection('**', '**')">
            <strong>B</strong>
          </button>
          <button type="button" aria-label="Курсив" @click="wrapSelection('_', '_')">
            <em>I</em>
          </button>
          <button type="button" aria-label="Маркированный список" @click="wrapSelection('- ')">≡</button>
          <span class="toolbar-spacer"></span>
          <span class="editor-hint">Пояснение к решению</span>
        </div>
        <label class="sr-only" for="task-response">Ваш комментарий к решению</label>
        <textarea
          id="task-response"
          ref="responseEditor"
          v-model="response"
          placeholder="Можно добавить пояснение к решению..."
          rows="4"
        ></textarea>
        <div class="editor-footer">
          <p v-if="feedback" class="inline-feedback" role="status">{{ feedback }}</p>
          <button class="button button-primary" type="submit" :disabled="submitting">
            {{ submitting ? 'Отправка…' : 'Отправить ответ' }}
          </button>
        </div>
      </form>
    </article>
    <p v-if="feedback && task?.explanation" class="task-explanation">{{ task.explanation }}</p>
  </section>
</template>
