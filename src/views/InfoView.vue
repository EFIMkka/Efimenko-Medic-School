<script setup>
import { onMounted, ref, watch } from 'vue'
import { api } from '../api'

const props = defineProps({
  slug: { type: String, required: true },
})

const rating = ref([])
const loading = ref(false)
const error = ref('')
const title = {
  rules: 'Правила сообщества',
  rating: 'Рейтинг учеников',
}

function taskWord(count) {
  const lastTwo = count % 100
  if (lastTwo >= 11 && lastTwo <= 14) return 'задач'
  const last = count % 10
  if (last === 1) return 'задача'
  if (last >= 2 && last <= 4) return 'задачи'
  return 'задач'
}

async function loadRating() {
  if (props.slug !== 'rating') return
  loading.value = true
  error.value = ''
  try {
    rating.value = await api.rating()
  } catch (requestError) {
    error.value = requestError.message
  } finally {
    loading.value = false
  }
}

watch(() => props.slug, loadRating)
onMounted(loadRating)
</script>

<template>
  <section class="page info-page">
    <header class="page-heading">
      <h1>{{ title[slug] }}</h1>
      <p v-if="slug === 'rating'" class="page-description">
        Десять участников с наибольшим числом успешно решённых задач.
      </p>
    </header>

    <div v-if="slug === 'rules'" class="info-panel rules-content prose">
      <p>
        Medical School — учебная площадка для практики и обмена знаниями. Задачи и статьи помогают
        учиться, но не заменяют медицинское образование, клинические рекомендации или решения
        лечащей команды.
      </p>
      <h2>Уважительное общение</h2>
      <p>
        Обсуждайте идеи и аргументы, а не личные качества собеседников. Не допускаются оскорбления,
        травля, дискриминация, угрозы, спам и публикация чужих персональных данных.
      </p>
      <h2>Ответственность за медицинскую информацию</h2>
      <p>
        Отделяйте подтверждённые сведения от предположений, приводите контекст и по возможности
        указывайте надёжные источники. Не выдавайте учебный пример за диагноз или назначение для
        конкретного человека. Для реальных симптомов и лечения обратитесь к квалифицированному
        медицинскому специалисту.
      </p>
      <h2>Конфиденциальность</h2>
      <p>
        Не размещайте имена, контакты, фотографии, документы и другие данные, по которым можно
        определить пациента или другого человека. Используйте только обезличенные учебные примеры,
        на публикацию которых у вас есть право.
      </p>
      <h2>Честное обучение</h2>
      <p>
        Отправляйте собственные ответы и отмечайте заимствованные материалы. Не публикуйте ответы и
        подсказки, которые раскрывают решение задачи другим участникам без необходимости.
      </p>
      <h2>Модерация</h2>
      <p>
        Администрация может удалять материалы, нарушающие правила, и ограничивать доступ при
        повторных нарушениях. Если вы заметили проблему, сообщите администрации через доступные
        каналы проекта.
      </p>
    </div>

    <div v-else-if="slug === 'rating'" class="info-panel rating-panel">
      <p v-if="loading" class="table-caption">Загрузка рейтинга…</p>
      <p v-if="error" class="form-error" role="alert">{{ error }}</p>
      <ol v-if="rating.length" class="rating-list">
        <li v-for="entry in rating" :key="entry.username" class="rating-row">
          <span class="rating-place">{{ entry.rank }}</span>
          <span class="rating-name">{{ entry.full_name }}</span>
          <span class="rating-count">{{ entry.solved_count }} {{ taskWord(entry.solved_count) }}</span>
        </li>
      </ol>
      <p v-else-if="!loading && !error" class="table-caption">
        Пока нет участников с решёнными задачами. Решите задачу, чтобы попасть в рейтинг.
      </p>
    </div>
  </section>
</template>
