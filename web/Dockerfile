# Sivon HQ — Growth Terminal frontend (Next.js 16, standalone output).
# Build context = web/:  docker build -t sivon-web web
FROM node:20-slim AS builder
WORKDIR /app
ENV NEXT_TELEMETRY_DISABLED=1
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
RUN npm run build

FROM node:20-slim AS runner
WORKDIR /app
ENV NODE_ENV=production NEXT_TELEMETRY_DISABLED=1 PORT=8080
# Standalone bundle = self-contained node server + only the deps it needs.
COPY --from=builder /app/.next/standalone ./
COPY --from=builder /app/.next/static ./.next/static
COPY --from=builder /app/public ./public
EXPOSE 8080
# API_BASE is supplied at runtime (the backend Cloud Run URL).
CMD ["node", "server.js"]
