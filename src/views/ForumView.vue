<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { RouterLink } from 'vue-router'
import { api } from '../api'

const props = defineProps({ currentUser: { type: Object, default: null } })
const emit = defineEmits(['sign-in'])
const search = ref('')
const topics = ref([])
const loading = ref(true)
const creating = ref(false)
const error = ref('')
const feedback = ref('')
const newTopic = reactive({ title: '', body: '' })
const filteredTopics = computed(() => {
  const query = search.value.trim().toLocaleLowerCase('ru')
  if (!query) return topics.value
  return topics.value.filter((topic) =>
    [topic.title, topic.author.full_name, topic.body].some((value) =>
      value.toLocaleLowerCase('ru').includes(query),
    ),
  )
})

async function loadTopics() {
  try {
    topics.value = await api.topics()
  } catch (requestError) {
    error.value = requestError.message
  } finally {
    loading.value = false
  }
}

async function submitTopic() {
  if (!props.currentUser) {
    emit('sign-in')
    return
  }
  error.value = ''
  try {
    await api.createTopic(newTopic)
    Object.assign(newTopic, { title: '', body: '' })
    creating.value = false
    feedback.value = 'Тема опубликована.'
    await loadTopics()
  } catch (requestError) {
    error.value = requestError.message
  }
}

onMounted(loadTopics)
</script>

<template>
  <section class="page">
    <header class="page-heading page-heading-row">
      <div>
        <h1>Форум</h1>
        <p class="page-description">Обсуждения и вопросы участников сообщества.</p>
      </div>
      <label class="search-field forum-search">
        <span class="sr-only">Поиск по форуму</span>
        <svg viewBox="0 0 24 24" aria-hidden="true">
          <circle cx="10.8" cy="10.8" r="6.8"></circle>
          <path d="m16 16 5 5"></path>
        </svg>
        <input v-model="search" type="search" placeholder="Поиск по темам" />
      </label>
    </header>

    <div class="forum-actions">
      <button class="button button-primary" type="button" @click="creating = !creating">
        {{ creating ? 'Отмена' : 'Новая тема' }}
      </button>
    </div>
    <form v-if="creating" class="admin-form forum-create-form" @submit.prevent="submitTopic">
      <label>Тема<input v-model="newTopic.title" maxlength="180" required /></label>
      <label>Сообщение<textarea v-model="newTopic.body" maxlength="10000" rows="4" required /></label>
      <button class="button button-primary" type="submit">Опубликовать тему</button>
    </form>

    <p v-if="error" class="form-error" role="alert">{{ error }}</p>
    <p v-if="feedback" class="inline-feedback" role="status">{{ feedback }}</p>
    <p v-if="loading" class="table-caption">Загрузка тем…</p>
    <div class="topic-grid">
      <RouterLink
        v-for="topic in filteredTopics"
        :key="topic.id"
        class="topic-card"
        :to="{ name: 'forum-topic', params: { topicId: topic.id } }"
      >
        <div class="topic-card-heading">
          <h2>{{ topic.title }}</h2>
          <time>{{ new Date(topic.created_at).toLocaleDateString('ru-RU') }}</time>
        </div>
        <p class="topic-author">{{ topic.author.full_name }}</p>
        <p class="topic-excerpt">{{ topic.body }}</p>
        <span class="topic-more">{{ topic.comment_count }} ответов · Подробнее</span>
      </RouterLink>
      <p v-if="!loading && filteredTopics.length === 0" class="empty-card">
        Тем пока нет. Создайте первую тему.
      </p>
    </div>
    <p class="table-caption">Показано тем: {{ filteredTopics.length }}</p>
  </section>
</template>
