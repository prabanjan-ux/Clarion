import request from './client.js'

export function generateMigrationReport(repositoryId, packageName, currentVersion, targetVersion, token) {
  return request('/routes/migration/report', {
    method: 'POST',
    token,
    body: {
      repository: repositoryId,
      package: packageName,
      current_version: currentVersion,
      target_version: targetVersion,
    },
  })
}
