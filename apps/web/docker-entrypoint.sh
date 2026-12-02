#!/bin/sh
# Render runtime config for the SPA from the container environment.
# docker-compose passes VITE_API_URL; default keeps the "/api" proxy path.
set -eu
cat > /usr/share/nginx/html/config.js <<EOF
window.__DRAFTDNA_API_URL__ = "${VITE_API_URL:-}";
EOF
