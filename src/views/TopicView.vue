<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { RouterLink, useRoute } from 'vue-router'
import { api } from '../api'
import { setPageMetadata } from '../seo'

const route = useRoute()
const props = defineProps({ currentUser: { type: Object, default: null } })
const emit = defineEmits(['sign-in'])
const topicId = computed(() => Number(route.params.topicId) || 1)
const topic = ref(null)
const replyDraft = ref('')
const loading = ref(true)
const submitting = ref(false)
const error = ref('')
const feedback = ref('')

async function loadTopic() {
  loading.value = true
  error.value = ''
  try {
    topic.value = await api.topic(topicId.value)
    const description = topic.value.body.replace(/\s+/g, ' ').trim()
    setPageMetadata({
      title: `${topic.value.title} — форум Medical School`,
      description:
        description.length > 160 ? `${description.slice(0, 157).trimEnd()}…` : description,
      path: route.path,
    })
  } catch (requestError) {
    error.value = requestError.message
    setPageMetadata({
      title: 'Обсуждение не найдено — Medical School',
      description: 'Запрошенное обсуждение форума не найдено.',
      path: route.path,
      robots: 'noindex, nofollow',
    })
  } finally {
    loading.value = false
  }
}

async function submitQuickReply() {
  const text = replyDraft.value.trim()
  if (!props.currentUser) {
    emit('sign-in')
    return
  }
  if (!text) {
    error.value = 'Введите текст ответа.'
    return
  }
  error.value = ''
  submitting.value = true
  try {
    await api.createComment(topicId.value, { body: text })
    replyDraft.value = ''
    feedback.value = 'Ответ добавлен.'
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
    <RouterLink class="button button-muted back-link" to="/forum">Вернуться</RouterLink>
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
        <p v-if="topic.comments.length === 0" class="table-caption">Ответов пока нет.</p>
      </section>

      <form class="quick-reply" @submit.prevent="submitQuickReply">
        <span class="avatar avatar-small" aria-hidden="true"></span>
        <label class="sr-only" for="quick-reply">Написать ответ</label>
        <input id="quick-reply" v-model="replyDraft" placeholder="Написать ответ..." />
        <RouterLink
          class="button button-outline"
          :to="{ name: 'forum-answer', params: { topicId: topic.id } }"
        >Открыть редактор</RouterLink>
        <button class="button button-primary" type="submit" :disabled="submitting">
          {{ submitting ? 'Отправка…' : 'Добавить ответ' }}
        </button>
      </form>
      <p v-if="feedback" class="inline-feedback reply-feedback" role="status">{{ feedback }}</p>
    </template>
  </section>
</template>
