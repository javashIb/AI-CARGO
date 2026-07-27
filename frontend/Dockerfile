# syntax=docker/dockerfile:1
# Development image — hot reload via the bind mounts in docker-compose.yml.
# The optimised multi-stage production build lands in P13.
FROM node:20-alpine

WORKDIR /app

RUN apk add --no-cache libc6-compat

# Dependency layer — cached until package.json changes.
COPY package.json package-lock.json* ./
RUN npm install

COPY . .

ENV NEXT_TELEMETRY_DISABLED=1 \
    HOSTNAME=0.0.0.0

EXPOSE 3000

CMD ["npm", "run", "dev"]
