# Stage 1: Build
FROM node:22-alpine AS builder

# API proxy target — the build captures this into the routes manifest
ARG API_TARGET=http://backend:8000
ENV API_TARGET=$API_TARGET

WORKDIR /app
COPY package.json ./
RUN npm ci
COPY . .
RUN npx next build

# Stage 2: Runtime
FROM node:22-alpine AS runtime

RUN addgroup -S app && adduser -S app -G app

WORKDIR /app
COPY --from=builder /app/.next/standalone ./
COPY --from=builder /app/.next/static ./.next/static
COPY --from=builder /app/public ./public

ENV PORT=3000

USER app

EXPOSE ${PORT}
CMD node server.js
