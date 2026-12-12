<script setup>
import { computed, ref } from 'vue'
import { RouterLink, useRoute } from 'vue-router'
import { addForumReply, forumTopics, getForumReplies } from '../data/mockData'

const route = useRoute()
const topicId = computed(() => Number(route.params.topicId) || 1)
const topic = computed(
  () => forumTopics.find((item) => item.id === topicId.value) ?? forumTopics[0],
)
const replies = computed(() => getForumReplies(topicId.value))
const replyDraft = ref('')
const feedback = ref('')

function submitQuickReply() {
  const text = replyDraft.value.trim()
  if (!text) {
    feedback.value = 'Введите текст ответа.'
    return
  }
  addForumReply(topicId.value, text)
  replyDraft.value = ''
  feedback.value = 'Ответ добавлен.'
}
</script>

<template>
  <section class="page topic-page">
    <header class="page-heading">
      <h1>{{ topic.title }}</h1>
    </header>
    <RouterLink class="button button-muted back-link" to="/forum">Вернуться</RouterLink>

    <article class="topic-post">
      <div class="post-heading">
        <div class="post-author">
          <span class="avatar avatar-small" aria-hidden="true"></span>
          <strong>{{ topic.author }}</strong>
        </div>
        <time>{{ topic.date }}</time>
      </div>
      <div class="prose post-copy">
        <p>
          {{ topic.excerpt }} Участники могут поделиться своим опытом, задать
          уточняющие вопросы и обсудить учебные материалы.
        </p>
        <p>
          Старайтесь аргументировать ответы и поддерживать доброжелательную
          атмосферу. Публикации в этом разделе являются частью учебного обсуждения.
        </p>
      </div>
    </article>

    <section class="replies" aria-label="Ответы">
      <article v-for="reply in replies" :key="reply.id" class="reply-card">
        <div class="post-heading">
          <div class="post-author">
            <span class="avatar avatar-small" aria-hidden="true"></span>
            <strong>{{ reply.author }}</strong>
          </div>
          <time>{{ reply.date }}</time>
        </div>
        <p class="reply-copy">{{ reply.text }}</p>
      </article>
    </section>

    <form class="quick-reply" @submit.prevent="submitQuickReply">
      <span class="avatar avatar-small" aria-hidden="true"></span>
      <label class="sr-only" for="quick-reply">Написать ответ</label>
      <input id="quick-reply" v-model="replyDraft" placeholder="Написать ответ..." />
      <RouterLink
        class="button button-outline"
        :to="{ name: 'forum-answer', params: { topicId: topic.id } }"
      >
        Открыть редактор
      </RouterLink>
      <button class="button button-primary" type="submit">Добавить ответ</button>
    </form>
    <p v-if="feedback" class="inline-feedback reply-feedback" role="status">{{ feedback }}</p>
  </section>
</template>
