# 🐾 PetCare - Lost & Found Pet Management System

A complete Flask web application for managing lost/found pets, vet appointments, and adoptions.

---

## 📁 Project Structure

```
petcare/
├── app.py                  # Main Flask application
├── database.sql            # MySQL database schema
├── requirements.txt        # Python dependencies
├── static/
│   ├── css/
│   │   └── style.css       # Complete stylesheet
│   ├── js/
│   │   └── main.js         # JavaScript functionality
│   └── uploads/            # Uploaded pet images
└── templates/
    ├── base.html           # Base layout with navbar & footer
    ├── home.html           # Landing page
    ├── login.html          # User login
    ├── register.html       # User registration
    ├── lost_pets.html      # Browse lost pets
    ├── found_pets.html     # Browse found pets
    ├── add_lost_pet.html   # Report lost pet form
    ├── add_found_pet.html  # Report found pet form
    ├── pet_detail.html     # Single pet detail + adoption
    ├── book_appointment.html # Book vet appointment
    ├── appointments.html   # My appointments
    ├── user_dashboard.html # User dashboard
    ├── admin_dashboard.html # Admin dashboard
    ├── admin_users.html    # Admin user management
    ├── admin_appointments.html # Admin appointment management
    ├── create_admin.html   # First-time admin setup
    └── 404.html            # Error page
```

---

## ⚙️ Setup Instructions

### Step 1: Install Python & MySQL
- Python 3.8+ from https://python.org
- MySQL Community Server from https://dev.mysql.com

### Step 2: Create Virtual Environment
```bash
python -m venv venv
# Windows:
venv\Scripts\activate
# Mac/Linux:
source venv/bin/activate
```

### Step 3: Install Dependencies
```bash
pip install -r requirements.txt
```

### Step 4: Setup Database
1. Open MySQL Workbench
2. Connect to your MySQL server
3. Open `database.sql` and run it (Ctrl+Shift+Enter)
4. This creates the `petcare_db` database with all tables

### Step 5: Configure Database Connection
Open `app.py` and update the `get_db()` function:
```python
def get_db():
    return pymysql.connect(
        host='localhost',
        user='root',        # Your MySQL username
        password='root',    # Your MySQL password
        database='petcare_db',
        ...
    )
```

### Step 6: Run the Application
```bash
python app.py
```

Open your browser: **http://localhost:5000**

---

## 👤 First-Time Setup

### Create Admin Account
1. Go to: **http://localhost:5000/admin/create**
2. Fill in admin name, email, and password
3. Login with admin credentials at /login

### Test User Registration
1. Go to: **http://localhost:5000/register**
2. Create a regular user account

---

## 🚀 Features

| Feature | Description |
|---------|-------------|
| 🔐 Auth | Registration, login, logout with hashed passwords |
| 🔍 Lost Pets | Report & search lost pets with images |
| 💚 Found Pets | Report found pets, adopt them |
| 📅 Appointments | Book vet appointments, track status |
| 👑 Admin | Dashboard with adoption approval, user & appointment management |
| 📱 Responsive | Mobile-friendly design |
| 🖼️ Images | Upload & preview pet photos |
| 🔒 Security | Password hashing, parameterized queries |

---

## 🔒 Security Notes

- Passwords hashed using `werkzeug.security` (PBKDF2-SHA256)
- All DB queries use parameterized statements (prevents SQL injection)
- Sessions managed server-side with Flask
- File uploads validated by extension and size (5MB max)
- Change `app.secret_key` before deploying!

