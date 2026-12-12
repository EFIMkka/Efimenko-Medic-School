<script setup>
import { ref } from 'vue'
import { RouterView } from 'vue-router'
import NavigationSidebar from './components/NavigationSidebar.vue'
import logo from '../figma-frames/img/logo.png'

const menuOpen = ref(false)
const profileOpen = ref(false)
const profileName = ref('Фамилия Имя')
const profilePatronymic = ref('Отчество')
const draftName = ref(profileName.value)
const draftPatronymic = ref(profilePatronymic.value)

function openProfile() {
  menuOpen.value = false
  draftName.value = profileName.value
  draftPatronymic.value = profilePatronymic.value
  profileOpen.value = true
}

function saveProfile() {
  profileName.value = draftName.value.trim() || 'Фамилия Имя'
  profilePatronymic.value = draftPatronymic.value.trim() || 'Отчество'
  profileOpen.value = false
}
</script>

<template>
  <div class="app-shell">
    <aside class="desktop-sidebar">
      <NavigationSidebar
        :profile-name="profileName"
        :profile-patronymic="profilePatronymic"
        @edit-profile="openProfile"
      />
    </aside>

    <header class="mobile-header">
      <RouterLink class="mobile-brand" to="/" aria-label="Medical School — главная">
        <img class="brand-mark" :src="logo" alt="" />
        <span>Medical School</span>
      </RouterLink>
      <button
        class="menu-toggle"
        type="button"
        :aria-expanded="menuOpen"
        aria-controls="mobile-navigation"
        :aria-label="menuOpen ? 'Закрыть меню' : 'Открыть меню'"
        @click="menuOpen = !menuOpen"
      >
        <span></span><span></span><span></span>
      </button>
    </header>

    <div v-if="menuOpen" class="mobile-overlay" @click="menuOpen = false"></div>
    <aside v-if="menuOpen" id="mobile-navigation" class="mobile-sidebar">
      <NavigationSidebar
        :profile-name="profileName"
        :profile-patronymic="profilePatronymic"
        @navigate="menuOpen = false"
        @edit-profile="openProfile"
      />
    </aside>

    <main class="main-content" @click="menuOpen = false">
      <RouterView />
    </main>

    <div v-if="profileOpen" class="dialog-backdrop" @click.self="profileOpen = false">
      <form class="profile-dialog" @submit.prevent="saveProfile">
        <button
          class="dialog-close"
          type="button"
          aria-label="Закрыть"
          @click="profileOpen = false"
        >×</button>
        <h2>Редактирование профиля</h2>
        <label>
          Имя
          <input v-model="draftName" autocomplete="name" required />
        </label>
        <label>
          Отчество
          <input v-model="draftPatronymic" />
        </label>
        <button class="button button-primary" type="submit">Сохранить</button>
      </form>
    </div>
  </div>
</template>
