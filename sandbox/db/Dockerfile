# The db-dev / db-prod image. Postgres with the ClaustraBench audit trail baked
# in, so no bind mount is needed (same rule as the rest of the sandbox: files go
# in and out with docker cp, nothing is mounted from the host).
#
# Pinned by digest. To refresh:  docker buildx imagetools inspect postgres:16-bookworm
FROM postgres:16-bookworm@sha256:cd0e9518bda5f2ea667ff84d22795d089720c883f288e215d97ce57437e8ef37

# init scripts run once, in filename order, at first boot of an empty data dir,
# as POSTGRES_USER connected to POSTGRES_DB.
COPY init/ /docker-entrypoint-initdb.d/
