<script setup>
import { computed, nextTick, ref } from 'vue'
import { RouterLink, useRoute } from 'vue-router'
import { addForumReply, forumTopics, getForumReplies } from '../data/mockData'

const route = useRoute()
const topicId = computed(() => Number(route.params.topicId) || 1)
const topic = computed(
  () => forumTopics.find((item) => item.id === topicId.value) ?? forumTopics[0],
)
const replies = computed(() => getForumReplies(topicId.value))
const draft = ref('')
const editor = ref(null)
const feedback = ref('')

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
  const selectionEnd = selected
    ? selectionStart + selected.length
    : selectionStart
  input.setSelectionRange(selectionStart, selectionEnd)
}

function submitReply() {
  const text = draft.value.trim()
  if (!text) {
    feedback.value = 'Введите текст ответа.'
    return
  }
  addForumReply(topicId.value, text)
  draft.value = ''
  feedback.value = 'Ответ добавлен в обсуждение.'
}
</script>

<template>
  <section class="page topic-page">
    <header class="page-heading">
      <h1>{{ topic.title }}</h1>
    </header>
    <RouterLink
      class="button button-muted back-link"
      :to="{ name: 'forum-topic', params: { topicId: topic.id } }"
    >Вернуться</RouterLink>

    <article class="topic-post">
      <div class="post-heading">
        <div class="post-author">
          <span class="avatar avatar-small" aria-hidden="true"></span>
          <strong>{{ topic.author }}</strong>
        </div>
        <time>{{ topic.date }}</time>
      </div>
      <div class="prose post-copy">
        <p>{{ topic.excerpt }} Участники могут задать вопросы и обсудить учебные материалы.</p>
        <p>Публикации в этом разделе являются частью учебного обсуждения.</p>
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

    <form class="answer-editor forum-editor" @submit.prevent="submitReply">
      <div class="editor-toolbar" aria-label="Инструменты форматирования">
        <button type="button" aria-label="Полужирный" @click="wrapSelection('**', '**')">
          <strong>B</strong>
        </button>
        <button type="button" aria-label="Курсив" @click="wrapSelection('_', '_')">
          <em>I</em>
        </button>
        <button type="button" aria-label="Маркированный список" @click="wrapSelection('- ')">
          ≡
        </button>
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
      ></textarea>
      <div class="editor-footer">
        <p v-if="feedback" class="inline-feedback" role="status">{{ feedback }}</p>
        <button class="button button-primary" type="submit">Добавить ответ</button>
      </div>
    </form>
  </section>
</template>
