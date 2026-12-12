<script setup>
import medicalTeam from '../../figma-frames/img/medical-team.png'
</script>

<template>
  <section class="page about-page">
    <header class="page-heading">
      <h1>О сайте Medical School</h1>
    </header>
    <div class="prose intro-copy">
      <p>
        Сайт работает для дизайнеров, верстальщиков, вебмастеров и всех, кто хочет
        изучать медицину в удобном интерактивном формате. Здесь можно разбирать
        учебные ситуации и обсуждать решения с коллегами.
      </p>
      <p>
        По своей сути проект является альтернативой традиционному обучению:
        участники решают задачи, обмениваются опытом и постепенно расширяют свои
        знания.
      </p>
    </div>
    <div class="about-illustration">
      <img :src="medicalTeam" alt="Иллюстрация медицинской команды" />
    </div>
  </section>
</template>
