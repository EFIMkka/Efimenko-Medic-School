<script setup>
import { computed, nextTick, onMounted, ref, watch } from 'vue'
import { RouterLink, useRoute } from 'vue-router'
import { api } from '../api'

const route = useRoute()
const props = defineProps({ currentUser: { type: Object, default: null } })
const emit = defineEmits(['sign-in'])
const topicId = computed(() => Number(route.params.topicId) || 1)
const topic = ref(null)
const draft = ref('')
const editor = ref(null)
const feedback = ref('')
const error = ref('')
const loading = ref(true)
const submitting = ref(false)

async function loadTopic() {
  loading.value = true
  error.value = ''
  try {
    topic.value = await api.topic(topicId.value)
  } catch (requestError) {
    error.value = requestError.message
  } finally {
    loading.value = false
  }
}

async function wrapSelection(prefix, suffix = '') {
  const input = editor.value
  if (!input) return
  const start = input.selectionStart
  const end = input.selectionEnd
  const selected = draft.value.slice(start, end)
  const replacement = `${prefix}${selected}${suffix}`
  draft.value = `${draft.value.slice(0, start)}${replacement}${draft.value.slice(end)}`
  await nextTick()
  input.focus()
  const selectionStart = start + prefix.length
  const selectionEnd = selected ? selectionStart + selected.length : selectionStart
  input.setSelectionRange(selectionStart, selectionEnd)
}

async function submitReply() {
  if (!props.currentUser) {
    emit('sign-in')
    return
  }
  const text = draft.value.trim()
  if (!text) {
    error.value = 'Введите текст ответа.'
    return
  }
  error.value = ''
  submitting.value = true
  try {
    await api.createComment(topicId.value, { body: text })
    draft.value = ''
    feedback.value = 'Ответ добавлен в обсуждение.'
    await loadTopic()
  } catch (requestError) {
    error.value = requestError.message
  } finally {
    submitting.value = false
  }
}

function formatDate(value) {
  return new Date(value).toLocaleString('ru-RU')
}

watch(topicId, loadTopic)
onMounted(loadTopic)
</script>

<template>
  <section class="page topic-page">
    <header class="page-heading">
      <h1>{{ topic?.title || 'Тема форума' }}</h1>
    </header>
    <RouterLink
      class="button button-muted back-link"
      :to="{ name: 'forum-topic', params: { topicId } }"
    >Вернуться</RouterLink>
    <p v-if="loading" class="table-caption">Загрузка обсуждения…</p>
    <p v-if="error" class="form-error" role="alert">{{ error }}</p>

    <template v-if="topic">
      <article class="topic-post">
        <div class="post-heading">
          <div class="post-author">
            <img v-if="topic.author.avatar_url" class="avatar avatar-small" :src="topic.author.avatar_url" alt="" />
            <span v-else class="avatar avatar-small" aria-hidden="true"></span>
            <strong>{{ topic.author.full_name }}</strong>
          </div>
          <time>{{ formatDate(topic.created_at) }}</time>
        </div>
        <div class="prose post-copy"><p>{{ topic.body }}</p></div>
      </article>

      <section class="replies" aria-label="Ответы">
        <article v-for="reply in topic.comments" :key="reply.id" class="reply-card">
          <div class="post-heading">
            <div class="post-author">
              <img v-if="reply.author.avatar_url" class="avatar avatar-small" :src="reply.author.avatar_url" alt="" />
              <span v-else class="avatar avatar-small" aria-hidden="true"></span>
              <strong>{{ reply.author.full_name }}</strong>
            </div>
            <time>{{ formatDate(reply.created_at) }}</time>
          </div>
          <p class="reply-copy">{{ reply.body }}</p>
        </article>
      </section>

      <form class="answer-editor forum-editor" @submit.prevent="submitReply">
        <div class="editor-toolbar" aria-label="Инструменты форматирования">
          <button type="button" aria-label="Полужирный" @click="wrapSelection('**', '**')">
            <strong>B</strong>
          </button>
          <button type="button" aria-label="Курсив" @click="wrapSelection('_', '_')">
            <em>I</em>
          </button>
          <button type="button" aria-label="Маркированный список" @click="wrapSelection('- ')">≡</button>
          <span class="toolbar-spacer"></span>
          <span class="editor-hint">Markdown</span>
        </div>
        <label class="sr-only" for="forum-answer">Текст ответа</label>
        <textarea
          id="forum-answer"
          ref="editor"
          v-model="draft"
          placeholder="Напишите ответ..."
          rows="7"
          maxlength="10000"
        ></textarea>
        <div class="editor-footer">
          <p v-if="feedback" class="inline-feedback" role="status">{{ feedback }}</p>
          <button class="button button-primary" type="submit" :disabled="submitting">
            {{ submitting ? 'Отправка…' : 'Добавить ответ' }}
          </button>
        </div>
      </form>
    </template>
  </section>
</template>
