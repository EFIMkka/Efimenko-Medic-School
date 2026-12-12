<script setup>
import { computed, ref } from 'vue'
import { RouterLink } from 'vue-router'
import { forumTopics } from '../data/mockData'

const search = ref('')
const filteredTopics = computed(() => {
  const query = search.value.trim().toLocaleLowerCase('ru')
  if (!query) return forumTopics
  return forumTopics.filter((topic) =>
    [topic.title, topic.author, topic.excerpt].some((value) =>
      value.toLocaleLowerCase('ru').includes(query),
    ),
  )
})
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

    <div class="topic-grid">
      <RouterLink
        v-for="topic in filteredTopics"
        :key="topic.id"
        class="topic-card"
        :to="{ name: 'forum-topic', params: { topicId: topic.id } }"
      >
        <div class="topic-card-heading">
          <h2>{{ topic.title }}</h2>
          <time>{{ topic.date }}</time>
        </div>
        <p class="topic-author">{{ topic.author }}</p>
        <p class="topic-excerpt">{{ topic.excerpt }}</p>
        <span class="topic-more">Подробнее</span>
      </RouterLink>
      <p v-if="filteredTopics.length === 0" class="empty-card">
        По вашему запросу тем не найдено.
      </p>
    </div>
    <p class="table-caption">Показано тем: {{ filteredTopics.length }}</p>
  </section>
</template>
