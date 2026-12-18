import { createRouter, createWebHashHistory } from 'vue-router'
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

const router = createRouter({
  history: createWebHashHistory(import.meta.env.BASE_URL),
  scrollBehavior: () => ({ top: 0 }),
  routes: [
    { path: '/', name: 'home', component: AboutView },
    { path: '/archive', name: 'archive', component: ArchiveView },
    { path: '/system', name: 'system', component: SystemView },
    { path: '/task/:taskId', name: 'task', component: TaskView },
    { path: '/admin', name: 'admin', component: AdminView },
    { path: '/forum', name: 'forum', component: ForumView },
    {
      path: '/forum/:topicId/answer',
      name: 'forum-answer',
      component: TopicAnswerView,
    },
    {
      path: '/forum/:topicId',
      name: 'forum-topic',
      component: TopicView,
    },
    { path: '/info/rules', name: 'rules', component: InfoView, props: { slug: 'rules' } },
    { path: '/info/rating', name: 'rating', component: InfoView, props: { slug: 'rating' } },
    { path: '/info/articles', name: 'articles', component: ArticlesView },
    {
      path: '/info/articles/:articleId',
      name: 'article',
      component: ArticlesView,
      props: { detail: true },
    },
    { path: '/:pathMatch(.*)*', redirect: '/' },
  ],
})

export default router
