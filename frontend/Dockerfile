# Stage 1: Build
FROM node:22-alpine AS builder

WORKDIR /app
COPY package.json ./
RUN npm install
COPY . .
RUN npx next build

# Stage 2: Runtime
FROM node:22-alpine AS runtime

WORKDIR /app
COPY --from=builder /app/.next/standalone ./
COPY --from=builder /app/.next/static ./.next/static
COPY --from=builder /app/public ./public

ENV NEXT_PUBLIC_API_URL=http://backend:8000
ENV PORT=3000

EXPOSE 3000
CMD ["node", "server.js"]
