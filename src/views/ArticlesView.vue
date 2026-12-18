<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import { api } from '../api'
import { setPageMetadata } from '../seo'

const props = defineProps({
  currentUser: { type: Object, default: null },
  detail: { type: Boolean, default: false },
})
const emit = defineEmits(['sign-in'])
const route = useRoute()
const router = useRouter()
const articles = ref([])
const article = ref(null)
const loading = ref(true)
const submitting = ref(false)
const error = ref('')
const feedback = ref('')
const composerOpen = ref(false)
const title = ref('')
const body = ref('')
const commentBody = ref('')
const articleId = computed(() => Number(route.params.articleId))

async function loadArticles() {
  loading.value = true
  error.value = ''
  try {
    if (props.detail) {
      article.value = await api.article(articleId.value)
      const description = article.value.body.replace(/\s+/g, ' ').trim()
      setPageMetadata({
        title: `${article.value.title} — Medical School`,
        description:
          description.length > 160 ? `${description.slice(0, 157).trimEnd()}…` : description,
        path: route.path,
        type: 'article',
      })
    } else {
      articles.value = await api.articles()
    }
  } catch (requestError) {
    error.value = requestError.message
    article.value = null
    if (props.detail) {
      setPageMetadata({
        title: 'Статья не найдена — Medical School',
        description: 'Запрошенная статья не найдена.',
        path: route.path,
        robots: 'noindex, nofollow',
      })
    }
  } finally {
    loading.value = false
  }
}

function openComposer() {
  if (!props.currentUser) {
    emit('sign-in')
    return
  }
  composerOpen.value = true
}

async function publishArticle() {
  error.value = ''
  submitting.value = true
  try {
    const created = await api.createArticle({ title: title.value, body: body.value })
    await router.push({ name: 'article', params: { articleId: created.id } })
    title.value = ''
    body.value = ''
    composerOpen.value = false
  } catch (requestError) {
    error.value = requestError.message
  } finally {
    submitting.value = false
  }
}

async function publishComment() {
  if (!props.currentUser) {
    emit('sign-in')
    return
  }
  const text = commentBody.value.trim()
  if (!text) {
    error.value = 'Напишите комментарий.'
    return
  }
  error.value = ''
  feedback.value = ''
  submitting.value = true
  try {
    await api.createArticleComment(articleId.value, { body: text })
    commentBody.value = ''
    feedback.value = 'Комментарий добавлен.'
    await loadArticles()
  } catch (requestError) {
    error.value = requestError.message
  } finally {
    submitting.value = false
  }
}

function formatDate(value) {
  return new Date(value).toLocaleDateString('ru-RU')
}

watch([() => props.detail, articleId], loadArticles)
onMounted(loadArticles)
</script>

<template>
  <section class="page articles-page">
    <header class="page-heading">
      <h1>{{ article?.title || 'Статьи' }}</h1>
      <p v-if="!detail" class="page-description">
        Учебные материалы сообщества. Участники могут публиковать статьи и обсуждать их.
      </p>
    </header>

    <RouterLink v-if="detail" class="button button-muted back-link" to="/info/articles">
      К списку статей
    </RouterLink>
    <p v-if="loading" class="table-caption">Загрузка статей…</p>
    <p v-if="error" class="form-error" role="alert">{{ error }}</p>

    <template v-if="!detail">
      <div class="forum-actions">
        <button class="button button-primary" type="button" @click="openComposer">
          Написать статью
        </button>
      </div>

      <form v-if="composerOpen" class="admin-form article-form" @submit.prevent="publishArticle">
        <h2>Новая статья</h2>
        <label>
          Заголовок
          <input v-model="title" minlength="5" maxlength="180" required />
        </label>
        <label>
          Текст статьи
          <textarea v-model="body" minlength="30" maxlength="20000" rows="9" required />
        </label>
        <div class="article-form-actions">
          <button class="button button-muted" type="button" @click="composerOpen = false">
            Отмена
          </button>
          <button class="button button-primary" type="submit" :disabled="submitting">
            {{ submitting ? 'Публикация…' : 'Опубликовать' }}
          </button>
        </div>
      </form>

      <div v-if="articles.length" class="article-list">
        <article v-for="item in articles" :key="item.id" class="article-card">
          <div class="article-card-meta">
            <span>{{ item.author?.full_name || 'Редакция Medical School' }}</span>
            <time>{{ formatDate(item.created_at) }}</time>
          </div>
          <h2><RouterLink :to="{ name: 'article', params: { articleId: item.id } }">{{ item.title }}</RouterLink></h2>
          <p class="article-preview">{{ item.body }}</p>
          <RouterLink class="article-read-more" :to="{ name: 'article', params: { articleId: item.id } }">
            Читать статью · {{ item.comment_count }}
            {{ item.comment_count === 1 ? 'комментарий' : 'комментариев' }}
          </RouterLink>
        </article>
      </div>
      <p v-else-if="!loading && !error" class="table-caption">Статей пока нет.</p>
    </template>

    <template v-else-if="article">
      <article class="article-detail">
        <div class="article-card-meta">
          <span>{{ article.author?.full_name || 'Редакция Medical School' }}</span>
          <time>{{ formatDate(article.created_at) }}</time>
        </div>
        <div class="prose article-body">{{ article.body }}</div>
      </article>

      <section class="article-comments" aria-label="Комментарии к статье">
        <h2>Комментарии ({{ article.comments.length }})</h2>
        <article v-for="comment in article.comments" :key="comment.id" class="article-comment">
          <div class="article-card-meta">
            <strong>{{ comment.author.full_name }}</strong>
            <time>{{ formatDate(comment.created_at) }}</time>
          </div>
          <p>{{ comment.body }}</p>
        </article>
        <p v-if="article.comments.length === 0" class="table-caption">Комментариев пока нет.</p>

        <form class="article-comment-form" @submit.prevent="publishComment">
          <label for="article-comment">Оставить комментарий</label>
          <textarea
            id="article-comment"
            v-model="commentBody"
            maxlength="10000"
            rows="3"
            placeholder="Поделитесь мнением по статье…"
            required
          />
          <button class="button button-primary" type="submit" :disabled="submitting">
            {{ submitting ? 'Отправка…' : 'Добавить комментарий' }}
          </button>
        </form>
        <p v-if="feedback" class="inline-feedback" role="status">{{ feedback }}</p>
      </section>
    </template>
  </section>
</template>
