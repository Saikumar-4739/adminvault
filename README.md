# 🏦 Admin Vault - Professional Management Dashboard

**Admin Vault** is a premium, high-performance internal administration dashboard built with a modern monorepo architecture. It streamlines employee management, Slack integrations, and complex data consolidation with a "wow" factor UI and robust backend services.

---

## ✨ Key Features

- **👔 Employee Directory**: Comprehensive management of personnel records and profiles.
- **🎫 Tickets & Asset Info**: Support ticket handling and IT asset tracking.
- **🧾 Procurement & Licenses**: Purchase workflows and software license management.
- **📚 Knowledge Base & Documents**: Searchable internal articles and document storage.
- **🔔 Notifications & Email**: Real-time WebSocket notifications and email delivery.
- **💬 Slack Multi-Integration**: Deep integration with Slack for user sync, group management, and automated notifications.
- **📋 Advanced Request Tracking**: Persistent table states, consolidated request views, and optimized data fetching.
- **📊 Real-time Analytics**: Beautiful data visualizations using Recharts and interactive dashboards.
- **🔐 Enterprise Security**: Multi-provider authentication (Google, Microsoft, Local) with JWT and Refresh Token flows.
- **🖨️ Document Generation**: Dynamic generation of QR codes, barcodes, PDF reports, and Excel exports.
- **🤖 AI Powered**: Integrated with Google Gemini for intelligent assistance and data insights.

---

## 🏗️ Project Structure

The project uses **Nx** for monorepo management, ensuring efficient builds and shared code across the stack.

```text
adminvault/
├── packages/
│   ├── frontend/         # Next.js 15+ React Application
│   ├── backend/          # NestJS REST & WebSocket API
│   │   └── src/app/features/  # asset-info, auth-users, dashboard, documents, email,
│   │                          # employees, knowledge-base, licenses, masters,
│   │                          # notifications, procurement, reports, tickets, websocket
│   └── libs/             # Shared Libraries
│       ├── shared-models/     # DB Entities & Type Definitions
│       ├── shared-services/   # Shared Business Logic
│       └── backend-utils/     # Node.js Utilities
├── documents/            # Configuration & Documentation
│   ├── environments/     # .env templates for Dev/Live
│   ├── deployment/       # deploy.sh & nginx.conf
│   └── sql/              # Manual SQL migrations (alters.sql)
└── uploads/              # Local storage for file uploads
```

---

## 🚀 Quick Start

### Prerequisites
- **Node.js**: v20 or higher
- **MySQL** (8+)
- **Git**

### Installation
1. Clone the repository:
   ```bash
   git clone <repository-url>
   cd adminvault
   ```

2. Install dependencies (using legacy peer deps for cross-package compatibility):
   ```bash
   npm install --legacy-peer-deps
   ```

### Configuration
1. Navigate to `documents/environments/`.
2. Create/update your environment file (e.g., `dev.env`).
3. Ensure the following variables are set:
   - Database: `DB_HOST`, `DB_PORT`, `DB_USERNAME`, `DB_PASSWORD`, `DB_DATABASE` (defaults: `localhost:3306`, `root` / `1234`, database `adminvault`)
   - Auth: `JWT_SECRET`, `JWT_REFRESH_SECRET_KEY`, `SESSION_SECRET`, `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, `GOOGLE_CALLBACK_URL`
   - App: `NODE_ENV`, `PORT` (default `3001`), `FRONTEND_URL`, `APP_AVS_SERVICE_URL`, `NEXT_PUBLIC_APP_AVS_SERVICE_URL`
   - Integrations: `SLACK_BOT_TOKEN`, `EMAIL_USER`, `EMAIL_PASS`
   - Uploads & limits: `UPLOAD_DIR`, `MAX_FILE_SIZE`, `RATE_LIMIT_TTL`, `RATE_LIMIT_MAX`

> **Note:** TypeORM `synchronize` is enabled outside production (tables are created automatically on a fresh MySQL database) and disabled in production. In production, apply schema changes manually (see `documents/sql/alters.sql`).

---

## 🛠️ Available Scripts

| Command | Description |
|:---|:---|
| `npm run dev` | 🚀 **Start everything** (Frontend + Backend) concurrently |
| `npm run dev:frontend` | 🎨 Start only the Frontend (Next.js) |
| `npm run dev:backend` | ⚙️ Start Backend with watch mode & lib rebuilds |
| `npm run build:all` | 📦 Build Shared, Backend, and Frontend for production |
| `npm run clean` | 🧹 Clean `node_modules` and build artifacts |
| `npm run start:backend` | 🟢 Run built Backend production server |

---

## 🚢 Deployment

`documents/deployment/deploy.sh` pulls the latest code, builds shared libs, backend and frontend, then restarts the backend via PM2 (`bosvault-backend`). An example Nginx config is in `documents/deployment/nginx.conf`.

---

## 📚 API Documentation

Once the backend is running, you can access the interactive **Swagger API Documentation** at:
👉 [http://localhost:3001/docs](http://localhost:3001/docs)

---

## 🛡️ License
This project is private and intended for internal use only.
