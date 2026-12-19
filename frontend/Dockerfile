FROM node:22-alpine AS builder
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
ARG VITE_API_URL=""
ENV VITE_API_URL=${VITE_API_URL}
RUN npm run build

FROM nginx:1.27-alpine AS runtime
RUN adduser -D -u 1000 appuser \
    && mkdir -p /var/cache/nginx/client_temp /var/cache/nginx/proxy_temp /var/log/nginx /usr/share/nginx/html \
    && chown -R appuser:appuser /var/cache/nginx /var/log/nginx /usr/share/nginx/html

# Redirect the PID file to /tmp (always writable by non-root)
# and remove the "user" directive (only meaningful when master runs as root)
RUN sed -i -E 's#^pid\s+.*#pid /tmp/nginx.pid;#' /etc/nginx/nginx.conf \
    && sed -i '/^user /d' /etc/nginx/nginx.conf

COPY --from=builder /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf

USER appuser
EXPOSE 8080
HEALTHCHECK --interval=10s --timeout=3s --start-period=5s --retries=3 \
  CMD wget -qO- http://localhost:8080/health || exit 1
CMD ["nginx", "-g", "daemon off;"]
