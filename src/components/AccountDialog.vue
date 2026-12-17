<script setup>
import { ref, watch } from 'vue'
import { api, downloadStatistics } from '../api'

const props = defineProps({
  mode: { type: String, required: true },
  currentUser: { type: Object, default: null },
})

const emit = defineEmits(['close', 'authenticated', 'user-updated', 'logged-out'])

const activeMode = ref(props.mode)
const username = ref('')
const password = ref('')
const fullName = ref(props.currentUser?.full_name ?? '')
const bio = ref(props.currentUser?.bio ?? '')
const avatarFile = ref(null)
const error = ref('')
const feedback = ref('')
const busy = ref(false)

watch(
  () => props.mode,
  (mode) => {
    activeMode.value = mode
    error.value = ''
    feedback.value = ''
  },
)

function chooseAvatar(event) {
  const file = event.target.files?.[0]
  avatarFile.value = file ?? null
  if (file && file.size > 2 * 1024 * 1024) {
    error.value = 'Изображение должно быть не больше 2 МБ.'
    avatarFile.value = null
    event.target.value = ''
  } else {
    error.value = ''
  }
}

async function submitAccount() {
  error.value = ''
  feedback.value = ''
  busy.value = true
  try {
    if (activeMode.value === 'profile') {
      let updated = await api.updateProfile({ full_name: fullName.value, bio: bio.value })
      if (avatarFile.value) {
        const formData = new FormData()
        formData.append('file', avatarFile.value)
        updated = await api.uploadAvatar(formData)
      }
      emit('user-updated', updated)
      feedback.value = 'Профиль сохранён.'
      avatarFile.value = null
      return
    }

    const user =
      activeMode.value === 'register'
        ? await api.register({ username: username.value, password: password.value, full_name: fullName.value })
        : await api.login({ username: username.value, password: password.value })
    emit('authenticated', user)
  } catch (requestError) {
    error.value = requestError.message
  } finally {
    busy.value = false
  }
}

async function removeAvatar() {
  error.value = ''
  busy.value = true
  try {
    const updated = await api.deleteAvatar()
    emit('user-updated', updated)
    feedback.value = 'Фото удалено.'
  } catch (requestError) {
    error.value = requestError.message
  } finally {
    busy.value = false
  }
}

async function savePdf() {
  error.value = ''
  busy.value = true
  try {
    await downloadStatistics()
  } catch (requestError) {
    error.value = requestError.message
  } finally {
    busy.value = false
  }
}

async function signOut() {
  error.value = ''
  busy.value = true
  try {
    await api.logout()
    emit('logged-out')
  } catch (requestError) {
    error.value = requestError.message
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <div class="dialog-backdrop" @click.self="emit('close')">
    <form class="profile-dialog account-dialog" @submit.prevent="submitAccount">
      <button class="dialog-close" type="button" aria-label="Закрыть" @click="emit('close')">×</button>

      <template v-if="activeMode === 'profile'">
        <h2>Личный кабинет</h2>
        <p class="account-username">@{{ currentUser.username }}</p>
        <label>
          Имя
          <input v-model="fullName" maxlength="120" required />
        </label>
        <label>
          О себе
          <textarea v-model="bio" maxlength="1000" rows="3"></textarea>
        </label>
        <label>
          Фото профиля (PNG, JPEG или GIF, до 2 МБ)
          <input type="file" accept="image/png,image/jpeg,image/gif" @change="chooseAvatar" />
        </label>
        <div class="account-actions">
          <button v-if="currentUser.avatar_url" class="button button-outline" type="button" :disabled="busy" @click="removeAvatar">
            Удалить фото
          </button>
          <button class="button button-outline" type="button" :disabled="busy" @click="savePdf">
            Скачать статистику PDF
          </button>
          <button class="button button-primary" type="submit" :disabled="busy">
            {{ busy ? 'Сохранение…' : 'Сохранить профиль' }}
          </button>
        </div>
        <button class="account-logout" type="button" :disabled="busy" @click="signOut">Выйти</button>
      </template>

      <template v-else>
        <h2>{{ activeMode === 'register' ? 'Регистрация' : 'Вход в аккаунт' }}</h2>
        <label>
          Логин
          <input v-model="username" autocomplete="username" minlength="3" maxlength="32" required />
        </label>
        <label v-if="activeMode === 'register'">
          Имя
          <input v-model="fullName" autocomplete="name" maxlength="120" required />
        </label>
        <label>
          Пароль
          <input
            v-model="password"
            :autocomplete="activeMode === 'register' ? 'new-password' : 'current-password'"
            :minlength="activeMode === 'register' ? 12 : 1"
            maxlength="128"
            type="password"
            required
          />
        </label>
        <button class="button button-primary" type="submit" :disabled="busy">
          {{ busy ? 'Подождите…' : activeMode === 'register' ? 'Создать аккаунт' : 'Войти' }}
        </button>
        <button
          class="account-switch"
          type="button"
          @click="activeMode = activeMode === 'register' ? 'login' : 'register'; error = ''"
        >
          {{ activeMode === 'register' ? 'Уже есть аккаунт? Войти' : 'Нет аккаунта? Зарегистрироваться' }}
        </button>
      </template>

      <p v-if="error" class="form-error" role="alert">{{ error }}</p>
      <p v-if="feedback" class="inline-feedback" role="status">{{ feedback }}</p>
    </form>
  </div>
</template>
