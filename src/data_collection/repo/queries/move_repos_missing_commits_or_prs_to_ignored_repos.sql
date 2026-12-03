BEGIN;

CREATE TABLE ignored_repos AS
SELECT *
FROM repos_metadata
WHERE commit_count = 0
   OR commit_count IS NULL
   OR pull_request_count = 0
   OR pull_request_count IS NULL;

DELETE
FROM repos_metadata
WHERE commit_count = 0
   OR commit_count IS NULL
   OR pull_request_count = 0
   OR pull_request_count IS NULL;

COMMIT;