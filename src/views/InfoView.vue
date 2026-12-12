<script setup>
import { computed } from 'vue'
import { RouterLink, useRoute } from 'vue-router'

const route = useRoute()
const titles = {
  rules: 'Правила',
  rating: 'Рейтинг',
  courses: 'Курсы',
  beginners: 'Новичкам',
  articles: 'Статьи',
  links: 'Ссылки',
  help: 'Работа в системе',
}
const title = computed(() => titles[route.params.slug] ?? 'Раздел')
</script>

<template>
  <section class="page info-page">
    <header class="page-heading">
      <h1>{{ title }}</h1>
    </header>
    <div class="info-panel">
      <p>
        Этот раздел включен в навигацию прототипа. Его содержимое можно добавить
        после согласования материалов.
      </p>
      <div class="info-actions">
        <RouterLink class="button button-primary" to="/archive">Перейти к задачам</RouterLink>
        <RouterLink class="button button-outline" to="/forum">Открыть форум</RouterLink>
      </div>
    </div>
  </section>
</template>
