
FROM node:22

# Set working directory
WORKDIR /app

# Copy package.json and install dependencies
COPY app/package.json app/package-lock.json ./
# Install exactly what the lockfile pins (patched transitive dependencies).
RUN npm ci

# Copy project files
COPY app/ .
COPY certs/ .

RUN npm run build

RUN npm install -g serve@14.2.8

CMD ["serve", "-s", "build", "--ssl-cert", "client.crt", "--ssl-key", "client.key", "--listen", "3000"]

# Expose port
EXPOSE 3000
