# CloudVault

A lightweight, self-hosted cloud file storage system built with Flask. Users can upload, manage, and download files through a secure web interface, while admins get full oversight with an activity audit trail.

![Python](https://img.shields.io/badge/Python-3.8+-blue?logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-2.3+-green?logo=flask&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-3-orange?logo=sqlite&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-yellow)

---

## Features

- **User Authentication** — Registration & login with Werkzeug password hashing
- **Role-Based Access Control** — Separate permissions for regular users and admins
- **File Management** — Upload, download, and delete files (16 MB limit)
- **File Categorization** — Organize files as General, Document, Image, or Video
- **Admin Dashboard** — View all users, all files, and recent activity system-wide
- **Account Management** — Admins can activate/deactivate user accounts
- **Activity Logging** — Every action (login, upload, download, delete) is recorded
- **Ownership Enforcement** — Users can only access their own files

## Tech Stack

| Layer | Technology |
|-------|------------|
| Backend | Python, Flask |
| Database | SQLite |
| Auth | Werkzeug (password hashing) |
| Frontend | HTML, Jinja2, Bootstrap 5 |

## Quick Start

### Prerequisites

- Python 3.8 or higher
- pip

### Installation

```bash
# Clone the repository
git clone https://github.com/your-username/CloudVault.git
cd CloudVault

# Install dependencies
pip install -r requirements.txt

# Run the application
python app.py
```

The app will be available at `http://localhost:5000`.

### Default Admin Credentials

| Field | Value |
|-------|-------|
| Username | `admin` |
| Password | `admin123` |

> **Note:** Change the default admin password before deploying to production.

## Project Structure

```
CloudVault/
├── app.py              # Flask application (routes, auth, DB logic)
├── requirements.txt    # Python dependencies
├── storage.db          # SQLite database (auto-created on first run)
├── uploads/            # User-uploaded files (auto-created)
└── templates/
    ├── base.html       # Shared layout template
    ├── login.html      # Login page
    ├── register.html   # Registration page
    ├── dashboard.html  # User dashboard & file manager
    ├── admin.html      # Admin dashboard
    └── error.html      # Error pages (403, 404)
```

## How It Works

1. **Register** a new account or log in with existing credentials
2. **Upload** files from the dashboard — choose a category to stay organized
3. **Download** or **delete** your files at any time
4. **Admins** can view all users, all files, and the 20 most recent activity logs, and toggle user accounts

## Security

- Passwords are hashed using Werkzeug's `generate_password_hash` — plain text is never stored
- File names are sanitized with `secure_filename` to prevent path traversal attacks
- Ownership checks enforce that users can only download/delete their own files
- `login_required` and `admin_required` decorators protect all sensitive routes
- Upload size is capped at 16 MB

## Deployment (Ubuntu)

```bash
sudo apt update && sudo apt install python3-pip -y
pip3 install -r requirements.txt
python3 app.py
```

Access from another machine: `http://<server-ip>:5000`

## Project Members

| Muhammad Abdullah
| Abdul Ahad
| M. Nail Ashraf
| Syed Zaid Tanveer 

## License

This project is open source and available under the [MIT License](LICENSE).
