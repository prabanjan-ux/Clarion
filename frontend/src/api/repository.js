import request from './client.js'

export function cloneRepo(githubUrl, token) {
  return request('/routes/repository/clone', {
    method: 'POST',
    token,
    body: { github_url: githubUrl },
  })
}

export function indexRepo(repository, token) {
  return request('/routes/repository/index', {
    method: 'POST',
    token,
    body: { repository },
  })
}

export function listRepos(token) {
  return request('/routes/repository/list', { token })
}

export function deleteRepo(repositoryId, token) {
  return request(`/routes/repository/${repositoryId}`, {
    method: 'DELETE',
    token,
  })
}
