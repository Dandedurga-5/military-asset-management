# Military Asset Management System

A full-stack web application for managing, monitoring, assigning, purchasing, and transferring assets across multiple bases. The system provides role-based access control, inventory tracking, dashboard analytics, and audit logging.

## Live Deployment

- **Frontend:** https://military-asset-management-app-beta.vercel.app
- **Backend API:** https://military-asset-management-1-sskk.onrender.com
- **Health Check:** https://military-asset-management-1-sskk.onrender.com/api/health

## Features

- User authentication using JWT.
- Role-based access control.
- Dashboard with asset and operational summaries.
- Inventory management (Create, Read, Update, Delete).
- Purchase management.
- Asset transfer management.
- Asset assignment management.
- Audit logs for tracking system activities.
- PostgreSQL database integration.
- Responsive React frontend.

## Technology Stack

| Component | Technology |
|---|---|
| Frontend | React.js |
| Build Tool | Vite |
| Backend | Python Flask |
| Database | PostgreSQL |
| ORM | SQLAlchemy |
| Authentication | JWT |
| API Communication | REST API |
| Frontend Hosting | Vercel |
| Backend Hosting | Render |
| Version Control | Git and GitHub |

## User Roles

### Admin
- Manage system users.
- Access system-wide information.
- Manage assets and operational records.
- View audit logs.

### Base Commander
- View base-related information.
- Monitor assigned assets.
- Access permitted base operations.

### Logistics Officer
- Manage permitted inventory and purchase operations.
- Handle asset transfers and assignments according to permissions.

## Project Structure

```text
military-asset-management/
│
├── backend/
│   ├── routes/
│   │   ├── auth.py
│   │   ├── assets.py
│   │   ├── dashboard.py
│   │   ├── purchases.py
│   │   ├── transfers.py
│   │   ├── assignments.py
│   │   └── audit.py
│   │
│   ├── app.py
│   ├── config.py
│   ├── models.py
│   ├── requirements.txt
│   └── .env.example
│
├── frontend/
│   ├── src/
│   │   ├── App.jsx
│   │   ├── App.css
│   │   ├── Inventory.jsx
│   │   ├── Purchases.jsx
│   │   ├── Transfers.jsx
│   │   ├── Assignments.jsx
│   │   └── AuditLogs.jsx
│   │
│   ├── package.json
│   └── index.html
│
├── .gitignore
└── README.md
```

## Installation and Setup

### Prerequisites

Install the following:

- Python 3
- Node.js and npm
- Git
- PostgreSQL (for PostgreSQL database setup)

### 1. Clone the Repository

```bash
git clone https://github.com/Dandedurga-5/military-asset-management.git
cd military-asset-management
```

### 2. Backend Setup

Navigate to the backend directory:

```bash
cd backend
```

Create a virtual environment:

```bash
python -m venv venv
```

Activate it on Windows:

```cmd
venv\Scripts\activate.bat
```

Install dependencies:

```bash
pip install -r requirements.txt
```

### 3. Configure Environment Variables

Create a `.env` file inside the backend directory.

Add the following configuration:

```env
SECRET_KEY=your_secret_key
JWT_SECRET_KEY=your_jwt_secret_key
DATABASE_URL=sqlite:///military_assets.db
```

For PostgreSQL, configure `DATABASE_URL` with your own PostgreSQL connection string using the `postgresql+psycopg2://` driver format.

**Important:** Never commit your real `.env` file, database credentials, or secret keys to GitHub.

### 4. Run the Backend

From the backend directory:

```bash
python app.py
```

Backend runs locally at:

```text
http://127.0.0.1:5000
```

Health endpoint:

```text
http://127.0.0.1:5000/api/health
```

### 5. Frontend Setup

Open another terminal and navigate to the frontend directory:

```bash
cd frontend
```

Install dependencies:

```bash
npm install
```

Run the development server:

```bash
npm run dev
```

Frontend runs locally at:

```text
http://localhost:5173
```

### 6. Production Build

To generate the production frontend build:

```bash
npm run build
```

The generated production files are stored in the `dist` directory.

## API Endpoints

Base URL:

```text
/api
```

| Module | Method | Endpoint | Description |
|---|---|---|---|
| Health | GET | `/health` | Check backend status |
| Authentication | POST | `/auth/login` | User login |
| Authentication | POST | `/auth/register` | User registration |
| Authentication | GET | `/auth/me` | Get current user |
| Dashboard | GET | `/dashboard/` | Dashboard summary |
| Assets | GET | `/assets/` | List assets |
| Assets | POST | `/assets/` | Create asset |
| Assets | PUT | `/assets/<id>` | Update asset |
| Assets | DELETE | `/assets/<id>` | Delete asset |
| Purchases | GET | `/purchases/` | List purchases |
| Purchases | POST | `/purchases/` | Create purchase |
| Transfers | GET | `/transfers/` | List transfers |
| Transfers | POST | `/transfers/` | Create transfer |
| Assignments | GET | `/assignments/` | List assignments |
| Assignments | POST | `/assignments/` | Create assignment |
| Audit | GET | `/audit/` | View audit logs |
| Audit | GET | `/audit/filters` | Get audit filters |

Protected endpoints require a JWT access token in the request header:

```text
Authorization: Bearer <access_token>
```

## Authentication

1. The first registered user in a fresh database automatically receives the Admin role.
2. Subsequent user registrations require an authenticated Admin.
3. Users log in using their registered email and password.
4. The backend issues a JWT access token after successful authentication.
5. Protected API endpoints validate the token before granting access.

## Database

The application uses SQLAlchemy for database operations.

Supported configuration:

- SQLite for local development.
- PostgreSQL for production deployment.

Database tables are initialized through SQLAlchemy.

## Deployment

### Frontend – Vercel

1. Connect the GitHub repository to Vercel.
2. Select `frontend` as the root directory.
3. Select Vite as the framework.
4. Set the build command to `npm run build`.
5. Set the output directory to `dist`.
6. Deploy the project.

### Backend – Render

1. Connect the GitHub repository to Render.
2. Set the root directory to `backend`.
3. Select Python as the runtime.
4. Set the build command:

```bash
pip install -r requirements.txt
```

5. Set the start command:

```bash
gunicorn app:app
```

6. Configure the following environment variables in Render:

```text
SECRET_KEY
JWT_SECRET_KEY
DATABASE_URL
FRONTEND_URL
```

Use your own private production values.

### Database – PostgreSQL

Configure the production PostgreSQL connection string through the Render `DATABASE_URL` environment variable.

## Security

- Passwords are stored using password hashing.
- JWT authentication protects restricted API endpoints.
- Role-based authorization controls access to operations.
- Environment variables are used for sensitive configuration.
- CORS restricts browser access to configured frontend origins.
- Private credentials should never be committed to version control.

## Author

**Dande Durga**

GitHub: https://github.com/Dandedurga-5

LinkedIn: https://www.linkedin.com/in/dande-durga-29178036a

## License

This project was developed as a full-stack application project. Add an explicit open-source license only if