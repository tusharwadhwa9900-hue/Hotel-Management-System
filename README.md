# Grand Horizon Hotel Management System
A Full-Stack Python web application for hotel management, featuring secure admin authentication, guest registries, room status configurations, dynamic booking calculations, and billing checkouts.
The project is structured into two parts:
1. **Anvil Application Package (`anvil_app/`)**: Pure Python client-side forms and server-side database modules compatible with the [Anvil (Antigravity UI)](https://anvil.works) platform.
2. **Local Development Simulator (`app.py` & `templates/`)**: A zero-dependency local Python web app (utilizing built-in `http.server` and SQLite) to test and run the application interface locally.
---
## Directory Structure
```text
e:/hotel managment/
├── README.md               # Setup and project documentation
├── app.py                  # Local Python server simulator with SQLite DB
├── hotel.db                # Auto-generated SQLite database (after running app.py)
├── templates/
│   └── index.html          # Sleek, dark-themed mockup UI for browser preview
└── anvil_app/              # Official Anvil-compatible package
    ├── anvil.yaml          # Database schemas and app configurations
    ├── server_code/
    │   └── ServerModule.py # Server-side CRUD callables (@anvil.server.callable)
    └── client_code/
        ├── LoginForm/      # Admin Login Form logic & layout template
        │   ├── __init__.py
        │   └── form_template.yaml
        └── DashboardForm/  # Main 4-Tab Dashboard Form logic & layout template
            ├── __init__.py
            └── form_template.yaml
```
---
## 1. How to Run Locally (Visual Simulator)
The local simulator runs purely on Python's standard library. No `pip install` commands are required.
1. **Start the Web Server**:
   Open a terminal in the project directory and run:
   ```bash
   python app.py
   ```
2. **Access the App**:
   Open your web browser and navigate to:
   [http://localhost:8000](http://localhost:8000)
3. **Log In**:
   * **Username**: `admin`
   * **Password**: `admin123`
4. **Stop the Server**:
   Press `Ctrl + C` in the terminal to stop the local web server.
---
## 2. How to Deploy to Anvil.works (Cloud Platform)
To move this codebase to a live production environment on Anvil:
1. Create a free account at [Anvil.works](https://anvil.works).
2. Start a new Blank App.
3. You can copy the code from the respective files into the Anvil web editor:
   * Copy the code in `anvil_app/server_code/ServerModule.py` to a new **Server Module**.
   * Copy the code in `anvil_app/client_code/LoginForm/__init__.py` and `DashboardForm/__init__.py` to their respective **Forms** in Anvil.
   * Add text box, dropdown, date picker, and button elements in Anvil's drag-and-drop designer, mapping their names (e.g., `txt_username`, `btn_login`) and binding click events as defined in the `form_template.yaml` files.
4. Set up database tables in Anvil's **Data Tables** service matching the schemas specified in the `anvil.yaml` configuration.
5. Click **Publish** to make your application live.
---
## Features Implemented
* **Secure Admin Authentication**: Server-side verification panel.
* **Customers Registry**: Create, read, and delete guest records dynamically.
* **Room Configuration**: Setup room numbers, pricing, and room types with live status tracking (`Available` / `Booked`).
* **Dynamic Booking Engine**: Linked dropdown selections with live Python-calculated room stay price estimates based on check-in/check-out dates.
* **Automated Checkout**: Releases rooms instantly, updates booking records, and generates formatted monospace receipts.
