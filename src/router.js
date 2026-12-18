import { createRouter, createWebHistory } from 'vue-router'
import AboutView from './views/AboutView.vue'
import AdminView from './views/AdminView.vue'
import ArticlesView from './views/ArticlesView.vue'
import ArchiveView from './views/ArchiveView.vue'
import ForumView from './views/ForumView.vue'
import SystemView from './views/SystemView.vue'
import TaskView from './views/TaskView.vue'
import TopicAnswerView from './views/TopicAnswerView.vue'
import TopicView from './views/TopicView.vue'
import InfoView from './views/InfoView.vue'
import { setPageMetadata } from './seo'

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  scrollBehavior: () => ({ top: 0 }),
  routes: [
    {
      path: '/',
      name: 'home',
      component: AboutView,
      meta: {
        title: 'Medical School — интерактивная медицинская школа',
        description:
          'Учебная платформа для молодых врачей: клинические задачи, статьи и профессиональное сообщество.',
      },
    },
    {
      path: '/archive',
      name: 'archive',
      component: ArchiveView,
      meta: {
        title: 'Архив клинических задач — Medical School',
        description:
          'Тренируйтесь на интерактивных учебных задачах и выбирайте темы для самостоятельной практики.',
      },
    },
    {
      path: '/system',
      name: 'system',
      component: SystemView,
      meta: {
        title: 'Состояние системы — Medical School',
        description: 'Статус работы учебной платформы Medical School.',
        robots: 'noindex, nofollow',
      },
    },
    {
      path: '/task/:taskId',
      name: 'task',
      component: TaskView,
      meta: {
        title: 'Клиническая задача — Medical School',
        description: 'Интерактивная учебная задача Medical School.',
        robots: 'noindex, nofollow',
      },
    },
    {
      path: '/admin',
      name: 'admin',
      component: AdminView,
      meta: {
        title: 'Панель администратора — Medical School',
        description: 'Управление учебной платформой Medical School.',
        robots: 'noindex, nofollow',
      },
    },
    {
      path: '/forum',
      name: 'forum',
      component: ForumView,
      meta: {
        title: 'Форум медицинского сообщества — Medical School',
        description:
          'Обсуждения учебных задач, вопросы и обмен опытом участников Medical School.',
      },
    },
    {
      path: '/forum/:topicId/answer',
      name: 'forum-answer',
      component: TopicAnswerView,
      meta: {
        title: 'Ответ в форуме — Medical School',
        description: 'Напишите ответ в обсуждении Medical School.',
        robots: 'noindex, nofollow',
      },
    },
    {
      path: '/forum/:topicId',
      name: 'forum-topic',
      component: TopicView,
      meta: {
        title: 'Обсуждение — форум Medical School',
        description: 'Обсуждение участников сообщества Medical School.',
      },
    },
    {
      path: '/info/rules',
      name: 'rules',
      component: InfoView,
      props: { slug: 'rules' },
      meta: {
        title: 'Правила сообщества — Medical School',
        description:
          'Правила общения, публикации медицинских материалов и защиты конфиденциальности в Medical School.',
      },
    },
    {
      path: '/info/rating',
      name: 'rating',
      component: InfoView,
      props: { slug: 'rating' },
      meta: {
        title: 'Рейтинг учеников — Medical School',
        description:
          'Десять активных участников Medical School с наибольшим количеством решённых учебных задач.',
      },
    },
    {
      path: '/info/articles',
      name: 'articles',
      component: ArticlesView,
      meta: {
        title: 'Медицинские статьи — Medical School',
        description:
          'Учебные статьи по клиническому мышлению и решению задач от редакции и участников Medical School.',
      },
    },
    {
      path: '/info/articles/:articleId',
      name: 'article',
      component: ArticlesView,
      props: { detail: true },
      meta: {
        title: 'Статья — Medical School',
        description: 'Учебная медицинская статья сообщества Medical School.',
        ogType: 'article',
      },
    },
    { path: '/:pathMatch(.*)*', redirect: '/' },
  ],
})

router.beforeEach((to) => {
  const legacyPath = window.location.hash.slice(1)
  if (to.path === '/' && legacyPath.startsWith('/')) {
    return { path: legacyPath, replace: true }
  }
})

router.afterEach((to) => {
  setPageMetadata({
    title: to.meta.title ?? 'Medical School — учебная платформа',
    description:
      to.meta.description ??
      'Учебная платформа Medical School для молодых врачей: клинические задачи, статьи и сообщество.',
    path: to.path,
    robots: to.meta.robots ?? 'index, follow',
    type: to.meta.ogType ?? 'website',
  })
})

export default router
