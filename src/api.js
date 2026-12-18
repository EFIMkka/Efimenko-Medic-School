let csrfToken = null

async function decodeResponse(response) {
  if (response.status === 204) return null
  const contentType = response.headers.get('content-type') ?? ''
  if (contentType.includes('application/json')) return response.json()
  return response
}

async function request(path, { method = 'GET', body, headers = {} } = {}) {
  const normalizedMethod = method.toUpperCase()
  const requestHeaders = new Headers(headers)
  let requestBody = body

  if (!['GET', 'HEAD', 'OPTIONS'].includes(normalizedMethod)) {
    const csrfResponse = await fetch('/api/auth/csrf', { credentials: 'same-origin' })
    if (!csrfResponse.ok) throw new Error('Не удалось подготовить безопасный запрос.')
    csrfToken = (await csrfResponse.json()).csrf_token
    requestHeaders.set('X-CSRF-Token', csrfToken)
  }

  if (body && !(body instanceof FormData) && typeof body !== 'string') {
    requestHeaders.set('Content-Type', 'application/json')
    requestBody = JSON.stringify(body)
  }

  const response = await fetch(`/api${path}`, {
    method: normalizedMethod,
    credentials: 'same-origin',
    headers: requestHeaders,
    body: requestBody,
  })
  if (!response.ok) {
    let message = `Ошибка запроса (${response.status}).`
    try {
      const error = await response.json()
      if (typeof error.detail === 'string') message = error.detail
    } catch {
      // Keep the HTTP status message when the server does not return JSON.
    }
    throw new Error(message)
  }
  return decodeResponse(response)
}

export const api = {
  request,
  me: () => request('/auth/me'),
  login: (credentials) => request('/auth/login', { method: 'POST', body: credentials }),
  register: (details) => request('/auth/register', { method: 'POST', body: details }),
  logout: () => request('/auth/logout', { method: 'POST' }),
  updateProfile: (profile) => request('/profile', { method: 'PATCH', body: profile }),
  uploadAvatar: (formData) =>
    request('/profile/avatar', { method: 'POST', body: formData }),
  deleteAvatar: () => request('/profile/avatar', { method: 'DELETE' }),
  tasks: () => request('/tasks'),
  task: (taskId) => request(`/tasks/${encodeURIComponent(taskId)}`),
  submitAnswer: (taskId, selectedOption, responseText = '') =>
    request(`/tasks/${encodeURIComponent(taskId)}/submissions`, {
      method: 'POST',
      body: { selected_option: selectedOption, response_text: responseText },
    }),
  topics: () => request('/forum/topics'),
  topic: (topicId) => request(`/forum/topics/${encodeURIComponent(topicId)}`),
  createTopic: (topic) => request('/forum/topics', { method: 'POST', body: topic }),
  createComment: (topicId, comment) =>
    request(`/forum/topics/${encodeURIComponent(topicId)}/comments`, {
      method: 'POST',
      body: comment,
    }),
  profileSubmissions: () => request('/profile/submissions'),
  rating: () => request('/rating'),
  articles: () => request('/articles'),
  article: (articleId) => request(`/articles/${encodeURIComponent(articleId)}`),
  createArticle: (article) => request('/articles', { method: 'POST', body: article }),
  createArticleComment: (articleId, comment) =>
    request(`/articles/${encodeURIComponent(articleId)}/comments`, {
      method: 'POST',
      body: comment,
    }),
  adminUsers: () => request('/admin/users'),
  adminTasks: () => request('/admin/tasks'),
  adminTopics: () => request('/admin/topics'),
  createAdmin: (account) => request('/admin/admins', { method: 'POST', body: account }),
  deleteUser: (accountId) =>
    request(`/admin/users/${encodeURIComponent(accountId)}`, { method: 'DELETE' }),
  createTask: (task) => request('/admin/tasks', { method: 'POST', body: task }),
  updateTask: (taskId, task) =>
    request(`/admin/tasks/${encodeURIComponent(taskId)}`, { method: 'PUT', body: task }),
  deleteTask: (taskId) =>
    request(`/admin/tasks/${encodeURIComponent(taskId)}`, { method: 'DELETE' }),
  deleteTopic: (topicId) =>
    request(`/admin/topics/${encodeURIComponent(topicId)}`, { method: 'DELETE' }),
  deleteComment: (commentId) =>
    request(`/admin/comments/${encodeURIComponent(commentId)}`, { method: 'DELETE' }),
}

export async function downloadStatistics() {
  const response = await request('/profile/statistics.pdf')
  const objectUrl = URL.createObjectURL(await response.blob())
  const link = document.createElement('a')
  link.href = objectUrl
  link.download = 'medic-school-statistics.pdf'
  document.body.append(link)
  link.click()
  link.remove()
  URL.revokeObjectURL(objectUrl)
}
