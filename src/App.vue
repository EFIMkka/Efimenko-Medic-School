<script setup>
import { onMounted, ref } from 'vue'
import { RouterView } from 'vue-router'
import AccountDialog from './components/AccountDialog.vue'
import NavigationSidebar from './components/NavigationSidebar.vue'
import { api } from './api'
import logo from '../figma-frames/img/logo.png'

const menuOpen = ref(false)
const accountMode = ref(null)
const currentUser = ref(null)

function openAccount() {
  menuOpen.value = false
  accountMode.value = currentUser.value ? 'profile' : 'login'
}

async function refreshUser() {
  try {
    currentUser.value = await api.me()
  } catch {
    currentUser.value = null
  }
}

onMounted(refreshUser)
</script>

<template>
  <div class="app-shell">
    <aside class="desktop-sidebar">
      <NavigationSidebar
        :current-user="currentUser"
        @edit-profile="openAccount"
        @sign-in="accountMode = 'login'"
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
        :current-user="currentUser"
        @navigate="menuOpen = false"
        @edit-profile="openAccount"
        @sign-in="accountMode = 'login'"
      />
    </aside>

    <main class="main-content" @click="menuOpen = false">
      <RouterView v-slot="{ Component }">
        <component
          :is="Component"
          :current-user="currentUser"
          @sign-in="accountMode = 'login'"
          @user-updated="refreshUser"
        />
      </RouterView>
    </main>

    <AccountDialog
      v-if="accountMode"
      :mode="accountMode"
      :current-user="currentUser"
      @close="accountMode = null"
      @authenticated="(user) => { currentUser = user; accountMode = null }"
      @user-updated="refreshUser"
      @logged-out="() => { currentUser = null; accountMode = null }"
    />
  </div>
</template>
