import request from './client.js'

export function createMigrationReport(repositoryId, packageName, currentVersion, targetVersion, token) {
  return request('/routes/migration/reports', {
    method: 'POST',
    token,
    body: {
      repository_id: repositoryId,
      package: packageName,
      current_version: currentVersion,
      target_version: targetVersion,
    },
  })
}

export function getMigrationReport(reportId, token) {
  return request(`/routes/migration/reports/${encodeURIComponent(reportId)}`, { token })
}
