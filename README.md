# MediRescue – Smart Emergency Medicine & Blood Availability Platform
> *Because Every Life Matters.*

## Tech Stack
- **Frontend:** HTML5, CSS3, JavaScript, Bootstrap 5, Bootstrap Icons, Chart.js
- **Backend:** Python, Flask (Modular Blueprints)
- **Database:** MySQL (XAMPP / phpMyAdmin)

## How to Run in VS Code + XAMPP
1. **Start XAMPP:** Open XAMPP Control Panel and start **Apache** and **MySQL**.
2. **Import Database:**
   - Open `http://localhost/phpmyadmin`
   - Click **Import** → select `database/medirescue.sql` → click **Go**.
3. **Open in VS Code:**
   - Open the `MediRescue` folder in VS Code.
   - Open the integrated terminal and run:
     ```bash
     pip install -r requirements.txt
     python app.py
     ```
4. **Open in Browser:** Go to `http://127.0.0.1:5000`

## Demo Login Credentials (Password: `MediRescue@123`)
- **Admin:** `admin@medirescue.com`
- **Patient:** `patient@medirescue.com`
- **Pharmacy:** `pharmacy1@medirescue.com`
- **Blood Bank:** `bloodbank1@medirescue.com`
- **Hospital:** `hospital@medirescue.com`
