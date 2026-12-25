import request from './client.js'

export function generateMigrationReport(repository, packageName, currentVersion, targetVersion, token) {
  return request('/routes/migration/report', {
    method: 'POST',
    token,
    body: {
      repository,
      package: packageName,
      current_version: currentVersion,
      target_version: targetVersion,
    },
  })
}
