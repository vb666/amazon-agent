FROM node:18-alpine

WORKDIR /app

# Install dependencies
COPY package.json package-lock.json* ./
RUN npm install

# Copy application code
COPY . .

EXPOSE 1003

CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0"]
