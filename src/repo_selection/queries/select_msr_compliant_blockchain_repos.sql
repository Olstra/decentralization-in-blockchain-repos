INSERT INTO repos
SELECT r.*
FROM repos_das_et_al AS r
WHERE r.blockchain IS NOT NULL
  AND r.contributors_count >= 5
  AND r.commit_count >= 1000
  AND r.star_count >= 10
  AND r.pull_request_count >= 20
  AND datetime(r.last_active) >= datetime('now', '-12 months')
  AND r.forked_from IS NULL
  AND r.language IS NOT NULL
  AND r.repo_data_last_updated_at IS NOT NULL;
