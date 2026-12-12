<script setup>
import { RouterLink } from 'vue-router'
import logo from '../../figma-frames/img/logo.png'
import crystal from '../../figma-frames/img/crystal.png'

defineProps({
  profileName: { type: String, default: 'Фамилия Имя' },
  profilePatronymic: { type: String, default: 'Отчество' },
})

defineEmits(['edit-profile', 'navigate'])

const groups = [
  {
    title: 'Информация',
    links: [
      { label: 'О школе', to: '/' },
      { label: 'Правила', to: '/info/rules' },
      { label: 'Форум', to: '/forum' },
      { label: 'Олимпиады', to: '/archive' },
    ],
  },
  {
    title: 'Задачник',
    links: [
      { label: 'Архив задач', to: '/archive' },
      { label: 'Состояние системы', to: '/system' },
      { label: 'Рейтинг', to: '/info/rating' },
      { label: 'Курсы', to: '/info/courses' },
    ],
  },
  {
    title: 'Методичка',
    links: [
      { label: 'Новичкам', to: '/info/beginners' },
      { label: 'Статьи', to: '/info/articles' },
      { label: 'Ссылки', to: '/info/links' },
      { label: 'Работа в системе', to: '/info/help' },
    ],
  },
]
</script>

<template>
  <nav class="side-nav" aria-label="Основная навигация">
    <RouterLink class="brand-card" to="/" @click="$emit('navigate')">
      <img class="brand-mark" :src="logo" alt="" />
      <span>Medical School</span>
    </RouterLink>

    <section class="nav-card profile-card">
      <h2>Профиль</h2>
      <div class="profile-summary">
        <span class="avatar" aria-hidden="true"></span>
        <p>{{ profileName }}<br />{{ profilePatronymic }}</p>
        <span class="rank"><img class="rank-gem" :src="crystal" alt="" /> Ур. 1</span>
      </div>
      <button class="profile-edit" type="button" @click="$emit('edit-profile')">
        Редактировать
      </button>
    </section>

    <section
      v-for="(group, index) in groups"
      :key="group.title"
      :class="['nav-card', 'nav-group', `nav-group-${index + 1}`]"
    >
      <h2>{{ group.title }}</h2>
      <RouterLink
        v-for="link in group.links"
        :key="link.label"
        :to="link.to"
        class="nav-link"
        @click="$emit('navigate')"
      >
        {{ link.label }}
      </RouterLink>
    </section>
  </nav>
</template>
