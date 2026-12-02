# DraftDNA web UI - local development image. Free, local-only.
# BUILD CONTEXT MUST BE THE REPO ROOT (the build needs packages/contracts):
#   docker build -f apps/web/Dockerfile .
# docker-compose.yml's web service currently sets `build: ./apps/web`; change
# it to `build: { context: ., dockerfile: apps/web/Dockerfile }` (one line -
# compose file is owned by the integrator, see apps/web/README.md).
FROM node:22-alpine AS build
WORKDIR /repo
COPY packages/contracts ./packages/contracts
COPY apps/web ./apps/web
WORKDIR /repo/apps/web
RUN npm ci --no-audit --no-fund
ARG VITE_API_URL=""
ENV VITE_API_URL=$VITE_API_URL
RUN npm run build

FROM nginx:1.27-alpine
COPY --from=build /repo/apps/web/dist /usr/share/nginx/html
COPY apps/web/docker-entrypoint.sh /docker-entrypoint.d/40-draftdna-config.sh
RUN chmod +x /docker-entrypoint.d/40-draftdna-config.sh
# SPA fallback for client-side routes (hash router makes this belt-and-braces).
RUN printf 'server {\n  listen 3000;\n  root /usr/share/nginx/html;\n  location / { try_files $uri $uri/ /index.html; }\n}\n' > /etc/nginx/conf.d/default.conf
EXPOSE 3000
