# Email Validation API Deployment

**Base URL**: `https://api.emailcheckerai.com/api/v1`

## 🔹 How to Run the Project

### 🔧 Steps:

1. **Build the Docker image:**
   ```bash
   docker build -t email-validator-app .
   ```

2. **Run the Docker container (Idempotent deployment):**
   This step safely stops and removes any existing container with the same name before starting a new instance, passing the environment variables from the `.env` file.
   ```bash
   docker stop email-validator-app || true
   docker rm email-validator-app || true
   docker run -d --name email-validator-app -p 8080:8080 --env-file .env email-validator-app
   ```
