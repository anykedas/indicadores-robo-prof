FROM node:24-alpine
WORKDIR /app
ENV NEXT_TELEMETRY_DISABLED=1
COPY package*.json ./
RUN npm ci --no-audit --no-fund
COPY . .
RUN npx next build --webpack && mkdir -p public && cp -r node_modules/monaco-editor/min/vs public/
CMD ["npx","next","start"]
