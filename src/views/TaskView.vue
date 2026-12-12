<script setup>
import { computed, nextTick, ref } from 'vue'
import { RouterLink, useRoute } from 'vue-router'
import { taskArchive } from '../data/mockData'

const route = useRoute()
const task = computed(
  () => taskArchive.find((item) => item.id === Number(route.params.taskId)) ?? taskArchive[0],
)
const selectedOption = ref(null)
const response = ref('')
const responseEditor = ref(null)
const feedback = ref('')

const options = ['Вариант 1', 'Вариант 2', 'Вариант 3', 'Вариант 4']

function submitAnswer() {
  if (selectedOption.value === null && !response.value.trim()) {
    feedback.value = 'Выберите вариант или напишите ответ.'
    return
  }
  feedback.value =
    selectedOption.value === 1
      ? 'Ответ принят. Проверка в этом прототипе демонстрационная.'
      : 'Ответ отправлен. Проверка в этом прототипе демонстрационная.'
}

async function wrapSelection(prefix, suffix = '') {
  const input = responseEditor.value
  if (!input) return
  const start = input.selectionStart
  const end = input.selectionEnd
  const selected = response.value.slice(start, end)
  const replacement = `${prefix}${selected}${suffix}`
  response.value = `${response.value.slice(0, start)}${replacement}${response.value.slice(end)}`
  await nextTick()
  input.focus()
  const selectionStart = start + prefix.length
  const selectionEnd = selected ? selectionStart + selected.length : selectionStart
  input.setSelectionRange(selectionStart, selectionEnd)
}
</script>

<template>
  <section class="page task-page">
    <header class="page-heading">
      <h1>Задача</h1>
    </header>
    <RouterLink class="button button-muted back-link" to="/archive">Вернуться</RouterLink>

    <article class="task-content">
      <div class="task-meta">
        <h2>{{ task.title }}</h2>
        <time>18 января 13:15</time>
      </div>
      <div class="prose task-description">
        <p>
          Перед вами учебная задача по теме «{{ task.topic }}». Внимательно изучите
          условия и выберите наиболее подходящий вариант ответа.
        </p>
        <p>
          В клинических ситуациях важно учитывать исходные данные, задавать
          уточняющие вопросы и обосновывать ход рассуждений. Используйте материалы
          курса и при необходимости обсудите свой подход на форуме.
        </p>
        <p>
          Это демонстрационный пример интерфейса. Текст и результат проверки не
          являются медицинской рекомендацией или оценкой реального клинического
          решения.
        </p>
      </div>

      <fieldset class="answer-options">
        <legend class="sr-only">Выберите вариант ответа</legend>
        <label v-for="(option, index) in options" :key="option" class="answer-option">
          <input v-model="selectedOption" type="radio" :value="index" />
          <span>{{ option }}</span>
        </label>
      </fieldset>

      <form class="answer-editor" @submit.prevent="submitAnswer">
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
          <span class="editor-hint">Демо-режим</span>
        </div>
        <label class="sr-only" for="task-response">Ваш комментарий к решению</label>
        <textarea
          id="task-response"
          ref="responseEditor"
          v-model="response"
          placeholder="Можно добавить пояснение к решению..."
          rows="4"
        ></textarea>
        <div class="editor-footer">
          <p v-if="feedback" class="inline-feedback" role="status">{{ feedback }}</p>
          <button class="button button-primary" type="submit">Отправить ответ</button>
        </div>
      </form>
    </article>
  </section>
</template>
