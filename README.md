# Case Management System

A web-based Case Management System developed using **Python and Django** to streamline internal case management operations, employee management, appointment tracking, and workflow monitoring.

## 📌 Project Overview

This Case Management System is designed to provide a centralized platform for managing children's case-related information and administrative operations.

The application helps authorized management staff organize client records, manage employees, track appointments, monitor case workflows, and view operational statistics through an administrative dashboard.

## 🎯 Objectives

- Centralize case-related information.
- Simplify employee and client management.
- Organize appointment records.
- Track case workflow progress.
- Implement role-based access control.
- Provide dashboard statistics and reports.
- Reduce manual administrative work.

## ✨ Key Features

### 1. Authentication
- Secure user login.
- User session management.
- Role-based access.

### 2. Dashboard
- Key Performance Indicators (KPIs).
- Case-related statistics.
- Performance visualizations.
- Centralized overview.

### 3. Employee Management
- Add employees.
- Edit employee information.
- Manage employee accounts.
- Administrator and Viewer roles.

### 4. Client Management
- Maintain children's case-related records.
- Organize client information.
- Support case management operations.

### 5. Appointment Management
- Maintain appointment information.
- Organize scheduling records.

### 6. Case Workflow Management
- Track case processing stages.
- Manage ABA-related workflow steps.
- Support insurance-specific requirements.
- Apply configurable case severity classifications.

### 7. Reports and Analytics
- Display available performance information.
- Monitor case-related statistics.
- Present information through dashboard visualizations.

## 🛠️ Technology Stack

| Technology | Purpose |
|---|---|
| Python | Backend programming |
| Django | Web framework |
| SQLite | Database |
| HTML5 | Frontend structure |
| CSS3 | Styling |
| JavaScript | Interactivity |
| Chart.js | Data visualization |

## 🏗️ Architecture

The application follows Django's **MVT (Model-View-Template)** architecture.

- **Model:** Defines database structure and data relationships.
- **View:** Handles application logic and requests.
- **Template:** Displays the user interface using HTML and Django Template Language.

### Application Flow

1. User accesses the application.
2. Django handles URL routing.
3. Authentication verifies user credentials.
4. Role-based permissions determine access.
5. Views process application requests.
6. Models communicate with the SQLite database.
7. Templates display the requested information.

## 👥 User Roles

| Role | Access |
|---|---|
| Administrator | Authorized management and editing operations |
| Viewer | View-only access to permitted information |

## 📂 Project Structure

The project contains the following Django applications:

- `accounts` – User account management.
- `appointments` – Appointment management.
- `clients` – Client-related records.
- `dashboard` – Dashboard and statistics.
- `reports` – Reporting functionality.
- `admin` – Administrative functionality.
- `auth` – Authentication-related functionality.

Django also uses built-in applications such as `sessions`.

*Note: The actual directory structure may differ depending on the project configuration.*

## ⚙️ Installation and Setup

### Prerequisites

- Python 3.14.6 (or a compatible supported version).
- pip package manager.
- Windows, Linux, or macOS.

### Step 1: Clone the repository

```bash
git clone <repository-url>
```

### Step 2: Navigate to the project directory

```bash
cd case-management-system
```

### Step 3: Create a virtual environment

```bash
python -m venv venv
```

### Step 4: Activate the virtual environment

**Windows:**

```bash
venv\Scripts\activate
```

### Step 5: Install dependencies

```bash
pip install django
```

If a `requirements.txt` file is available, use:

```bash
pip install -r requirements.txt
```

### Step 6: Apply database migrations

```bash
python manage.py migrate
```

### Step 7: Create an administrator account

```bash
python manage.py createsuperuser
```

### Step 8: Run the development server

```bash
python manage.py runserver
```

Open the application in your browser:

```text
http://127.0.0.1:8000/
```

## 🔐 Security Considerations

- Authentication for authorized users.
- Role-based access restrictions.
- Django password hashing.
- CSRF protection.
- Session-based user management.

Production deployment requires additional security configuration, data protection, backups, and compliance validation.

## 🚀 Future Enhancements

- PostgreSQL database integration.
- Cloud deployment.
- Automated appointment notifications.
- Advanced analytics and reporting.
- Secure document management.
- Audit logging.
- Data backup and recovery.
- API integration with external services.

## 🎓 Learning Outcomes

This project demonstrates practical knowledge of:

- Python programming.
- Django web development.
- Database management.
- Django MVT architecture.
- Authentication and authorization.
- CRUD operations.
- Frontend and backend integration.
- Dashboard development and data visualization.

## 👨‍💻 Project Information

**Project Name:** Case Management System

**Project Type:** Web-Based Application

**Backend:** Python / Django

**Database:** SQLite

**Primary Purpose:** Internal Case Management and Administrative Operations

---

*Developed as a web application to improve the organization and management of internal case-related operations.*
