import os
import sys
import json
import sqlite3
from datetime import datetime
from http.server import BaseHTTPRequestHandler, HTTPServer
import urllib.parse

PORT = 8000
DB_FILE = "hotel.db"

# ----------------- DATABASE UTILITIES -----------------

def get_db_connection():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Initializes the database schema and inserts default/sample data."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Create customers table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS customers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            mobile TEXT NOT NULL,
            id_number TEXT UNIQUE NOT NULL
        )
    """)
    
    # Create rooms table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS rooms (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            room_number TEXT UNIQUE NOT NULL,
            room_type TEXT NOT NULL,
            price REAL NOT NULL,
            status TEXT NOT NULL DEFAULT 'Available'
        )
    """)
    
    # Create bookings table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS bookings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id INTEGER NOT NULL,
            room_id INTEGER NOT NULL,
            check_in TEXT NOT NULL,
            check_out TEXT NOT NULL,
            total_cost REAL NOT NULL,
            status TEXT NOT NULL DEFAULT 'Active',
            FOREIGN KEY (customer_id) REFERENCES customers (id) ON DELETE CASCADE,
            FOREIGN KEY (room_id) REFERENCES rooms (id)
        )
    """)
    
    conn.commit()

    # Seed default data if rooms are empty
    cursor.execute("SELECT COUNT(*) FROM rooms")
    if cursor.fetchone()[0] == 0:
        rooms_to_seed = [
            ("101", "Standard", 80.00, "Available"),
            ("102", "Standard", 80.00, "Available"),
            ("201", "Deluxe", 130.00, "Available"),
            ("202", "Deluxe", 130.00, "Available"),
            ("301", "Suite", 250.00, "Available"),
            ("302", "Suite", 250.00, "Available")
        ]
        cursor.executemany("""
            INSERT INTO rooms (room_number, room_type, price, status)
            VALUES (?, ?, ?, ?)
        """, rooms_to_seed)
        conn.commit()
        print("[Database] Seeded 6 default rooms.")
        
    # Seed default customer if empty
    cursor.execute("SELECT COUNT(*) FROM customers")
    if cursor.fetchone()[0] == 0:
        customers_to_seed = [
            ("John Doe", "9876543210", "ID1001"),
            ("Jane Smith", "8765432109", "ID1002")
        ]
        cursor.executemany("""
            INSERT INTO customers (name, mobile, id_number)
            VALUES (?, ?, ?)
        """, customers_to_seed)
        conn.commit()
        print("[Database] Seeded 2 default customers.")
        
    conn.close()

# ----------------- HTTP REQUEST HANDLER -----------------

class HotelRequestHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        # Override to suppress verbose default console logging, keeps terminal clean
        sys.stdout.write("%s - - [%s] %s\n" %
                         (self.address_string(),
                          self.log_date_time_string(),
                          format%args))

    def send_json_response(self, data, status_code=200):
        self.send_response(status_code)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS, DELETE')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()
        self.wfile.write(json.dumps(data).encode('utf-8'))

    def do_OPTIONS(self):
        # Handle CORS preflight request
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS, DELETE')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()

    def do_GET(self):
        parsed_url = urllib.parse.urlparse(self.path)
        path = parsed_url.path

        # API Endpoints
        if path == "/api/customers":
            self.handle_get_customers()
        elif path == "/api/rooms":
            self.handle_get_rooms()
        elif path == "/api/rooms/available":
            self.handle_get_available_rooms()
        elif path == "/api/bookings/active":
            self.handle_get_active_bookings()
        
        # Static UI Files
        elif path == "/" or path == "/index.html":
            self.serve_html_file("templates/index.html")
        else:
            # Fallback to serving 404
            self.send_error(404, "File Not Found")

    def do_POST(self):
        content_length = int(self.headers.get('Content-Length', 0))
        post_data = self.rfile.read(content_length)
        
        try:
            payload = json.loads(post_data.decode('utf-8')) if post_data else {}
        except Exception:
            payload = {}

        path = self.path

        if path == "/api/login":
            self.handle_login(payload)
        elif path == "/api/customers":
            self.handle_add_customer(payload)
        elif path == "/api/rooms":
            self.handle_add_room(payload)
        elif path == "/api/bookings/calculate":
            self.handle_calculate_cost(payload)
        elif path == "/api/bookings":
            self.handle_create_booking(payload)
        elif path == "/api/checkout":
            self.handle_checkout(payload)
        else:
            self.send_error(404, "Endpoint Not Found")

    def do_DELETE(self):
        parsed_url = urllib.parse.urlparse(self.path)
        path = parsed_url.path
        
        if path.startswith("/api/customers/"):
            try:
                customer_id = int(path.split("/")[-1])
                self.handle_delete_customer(customer_id)
            except ValueError:
                self.send_json_response({"success": False, "error": "Invalid customer ID"}, 400)
        else:
            self.send_error(404, "Endpoint Not Found")

    # ----------------- ENDPOINT HANDLERS -----------------

    def serve_html_file(self, filepath):
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                content = f.read()
            self.send_response(200)
            self.send_header('Content-Type', 'text/html')
            self.end_headers()
            self.wfile.write(content.encode('utf-8'))
        except IOError:
            self.send_error(404, f"File {filepath} not found")

    def handle_login(self, payload):
        username = payload.get("username")
        password = payload.get("password")
        
        # Simulate verify_admin server-callable
        if username == "admin" and password == "admin123":
            self.send_json_response({"success": True})
        else:
            self.send_json_response({"success": False, "error": "Invalid admin credentials"}, 401)

    def handle_get_customers(self):
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM customers ORDER BY id DESC")
        rows = cursor.fetchall()
        customers = [dict(r) for r in rows]
        conn.close()
        self.send_json_response(customers)

    def handle_add_customer(self, payload):
        name = payload.get("name", "").strip()
        mobile = payload.get("mobile", "").strip()
        id_number = payload.get("id_number", "").strip()
        
        if not name or not mobile or not id_number:
            self.send_json_response({"success": False, "error": "Name, Mobile, and ID Number are required."}, 400)
            return

        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("""
                INSERT INTO customers (name, mobile, id_number)
                VALUES (?, ?, ?)
            """, (name, mobile, id_number))
            conn.commit()
            new_id = cursor.lastrowid
            self.send_json_response({"success": True, "id": new_id})
        except sqlite3.IntegrityError:
            self.send_json_response({"success": False, "error": f"Customer with ID Number '{id_number}' already exists."}, 400)
        finally:
            conn.close()

    def handle_delete_customer(self, customer_id):
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Clean up any active room bookings associated with this customer
        cursor.execute("SELECT room_id FROM bookings WHERE customer_id = ? AND status = 'Active'", (customer_id,))
        active_rooms = cursor.fetchall()
        for row in active_rooms:
            cursor.execute("UPDATE rooms SET status = 'Available' WHERE id = ?", (row["room_id"],))
            
        cursor.execute("DELETE FROM bookings WHERE customer_id = ?", (customer_id,))
        cursor.execute("DELETE FROM customers WHERE id = ?", (customer_id,))
        conn.commit()
        conn.close()
        self.send_json_response({"success": True})

    def handle_get_rooms(self):
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM rooms ORDER BY room_number ASC")
        rooms = [dict(r) for r in cursor.fetchall()]
        conn.close()
        self.send_json_response(rooms)

    def handle_get_available_rooms(self):
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM rooms WHERE status = 'Available' ORDER BY room_number ASC")
        rooms = [dict(r) for r in cursor.fetchall()]
        conn.close()
        self.send_json_response(rooms)

    def handle_add_room(self, payload):
        room_number = payload.get("room_number", "").strip()
        room_type = payload.get("room_type")
        price = payload.get("price")
        
        if not room_number or not room_type or price is None:
            self.send_json_response({"success": False, "error": "Room Number, Room Type, and Price are required."}, 400)
            return
            
        try:
            price_val = float(price)
            if price_val <= 0:
                self.send_json_response({"success": False, "error": "Price must be positive."}, 400)
                return
        except ValueError:
            self.send_json_response({"success": False, "error": "Price must be a number."}, 400)
            return

        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("""
                INSERT INTO rooms (room_number, room_type, price, status)
                VALUES (?, ?, ?, 'Available')
            """, (room_number, room_type, price_val))
            conn.commit()
            new_id = cursor.lastrowid
            self.send_json_response({"success": True, "id": new_id})
        except sqlite3.IntegrityError:
            self.send_json_response({"success": False, "error": f"Room Number '{room_number}' already exists."}, 400)
        finally:
            conn.close()

    def handle_calculate_cost(self, payload):
        price = payload.get("price", 0.0)
        check_in_str = payload.get("check_in")
        check_out_str = payload.get("check_out")
        
        if not check_in_str or not check_out_str:
            self.send_json_response({"total_cost": 0.0, "nights": 0})
            return
            
        try:
            check_in = datetime.strptime(check_in_str, "%Y-%m-%d").date()
            check_out = datetime.strptime(check_out_str, "%Y-%m-%d").date()
            delta = check_out - check_in
            nights = delta.days
            
            if nights <= 0:
                self.send_json_response({"total_cost": 0.0, "nights": 0})
                return
                
            total_cost = float(price) * nights
            self.send_json_response({"total_cost": total_cost, "nights": nights})
        except Exception as e:
            self.send_json_response({"total_cost": 0.0, "nights": 0, "error": str(e)}, 400)

    def handle_get_active_bookings(self):
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT b.id as booking_id, b.check_in, b.check_out, b.total_cost, b.status as booking_status,
                   c.id as customer_id, c.name as customer_name, c.mobile as customer_mobile, c.id_number as customer_id_number,
                   r.id as room_id, r.room_number, r.room_type, r.price as room_price
            FROM bookings b
            JOIN customers c ON b.customer_id = c.id
            JOIN rooms r ON b.room_id = r.id
            WHERE b.status = 'Active'
            ORDER BY b.id DESC
        """)
        
        bookings = []
        for row in cursor.fetchall():
            bookings.append({
                "id": row["booking_id"],
                "check_in": row["check_in"],
                "check_out": row["check_out"],
                "total_cost": row["total_cost"],
                "status": row["booking_status"],
                "customer": {
                    "id": row["customer_id"],
                    "name": row["customer_name"],
                    "mobile": row["customer_mobile"],
                    "id_number": row["customer_id_number"]
                },
                "room": {
                    "id": row["room_id"],
                    "room_number": row["room_number"],
                    "room_type": row["room_type"],
                    "price": row["room_price"]
                }
            })
        conn.close()
        self.send_json_response(bookings)

    def handle_create_booking(self, payload):
        customer_id = payload.get("customer_id")
        room_id = payload.get("room_id")
        check_in = payload.get("check_in")
        check_out = payload.get("check_out")
        
        if not customer_id or not room_id or not check_in or not check_out:
            self.send_json_response({"success": False, "error": "Customer, Room, Check-In, and Check-Out dates are required."}, 400)
            return

        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Verify room is still available
        cursor.execute("SELECT status, price FROM rooms WHERE id = ?", (room_id,))
        room = cursor.fetchone()
        if not room:
            self.send_json_response({"success": False, "error": "Room not found."}, 404)
            conn.close()
            return
            
        if room["status"] != "Available":
            self.send_json_response({"success": False, "error": "Room is no longer available."}, 400)
            conn.close()
            return
            
        try:
            # Calculate total cost
            c_in = datetime.strptime(check_in, "%Y-%m-%d").date()
            c_out = datetime.strptime(check_out, "%Y-%m-%d").date()
            nights = (c_out - c_in).days
            if nights <= 0:
                self.send_json_response({"success": False, "error": "Check-out date must be after check-in date."}, 400)
                conn.close()
                return
                
            total_cost = room["price"] * nights
            
            # Insert booking
            cursor.execute("""
                INSERT INTO bookings (customer_id, room_id, check_in, check_out, total_cost, status)
                VALUES (?, ?, ?, ?, ?, 'Active')
            """, (customer_id, room_id, check_in, check_out, total_cost))
            
            # Update room status to Booked
            cursor.execute("UPDATE rooms SET status = 'Booked' WHERE id = ?", (room_id,))
            
            conn.commit()
            self.send_json_response({"success": True})
        except Exception as e:
            self.send_json_response({"success": False, "error": str(e)}, 500)
        finally:
            conn.close()

    def handle_checkout(self, payload):
        booking_id = payload.get("booking_id")
        
        if not booking_id:
            self.send_json_response({"success": False, "error": "Booking ID is required."}, 400)
            return

        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Get booking detail
        cursor.execute("""
            SELECT b.check_in, b.check_out, b.total_cost,
                   c.name as customer_name, c.mobile as customer_mobile, c.id_number as customer_id_number,
                   r.id as room_id, r.room_number, r.room_type, r.price as room_price
            FROM bookings b
            JOIN customers c ON b.customer_id = c.id
            JOIN rooms r ON b.room_id = r.id
            WHERE b.id = ? AND b.status = 'Active'
        """, (booking_id,))
        
        booking = cursor.fetchone()
        if not booking:
            self.send_json_response({"success": False, "error": "Active booking not found."}, 404)
            conn.close()
            return
            
        room_id = booking["room_id"]
        
        try:
            # 1. Update booking status
            cursor.execute("UPDATE bookings SET status = 'Checked Out' WHERE id = ?", (booking_id,))
            
            # 2. Update room status to Available
            cursor.execute("UPDATE rooms SET status = 'Available' WHERE id = ?", (room_id,))
            conn.commit()
            
            # Calculate nights stayed
            c_in = datetime.strptime(booking["check_in"], "%Y-%m-%d").date()
            c_out = datetime.strptime(booking["check_out"], "%Y-%m-%d").date()
            nights = (c_out - c_in).days
            if nights <= 0:
                nights = 1
                
            # 3. Generate receipt string (matches ServerModule.py receipt template)
            receipt_border = "=" * 45
            invoice = f"""{receipt_border}
             GRAND HORIZON HOTEL
               INVOICE / RECEIPT
{receipt_border}
Invoice Date:  {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
Customer Name: {booking['customer_name']}
Mobile No:     {booking['customer_mobile']}
ID Number:     {booking['customer_id_number']}
---------------------------------------------
Room Number:   {booking['room_number']}
Room Type:     {booking['room_type']}
Price/Night:   ${booking['room_price']:.2f}
Check-In:      {booking['check_in']}
Check-Out:     {booking['check_out']}
Nights Stayed: {nights}
---------------------------------------------
TOTAL AMOUNT:  ${booking['total_cost']:.2f}
STATUS:        PAID & CHECKED OUT
{receipt_border}
        Thank you for staying with us!
{receipt_border}"""
            
            self.send_json_response({"success": True, "invoice": invoice})
        except Exception as e:
            self.send_json_response({"success": False, "error": str(e)}, 500)
        finally:
            conn.close()

# ----------------- MAIN RUNNER -----------------

def run(server_class=HTTPServer, handler_class=HotelRequestHandler):
    print("[Database] Initializing SQLite database...")
    init_db()
    
    # Ensure templates folder exists
    os.makedirs("templates", exist_ok=True)
    
    server_address = ('', PORT)
    httpd = server_class(server_address, handler_class)
    print(f"\n[Server] Grand Horizon Hotel Management System is running!")
    print(f"[Server] Open browser to: http://localhost:{PORT}")
    print(f"[Server] Default Admin Credentials -> Username: admin | Password: admin123")
    print("[Server] Press Ctrl+C to stop.\n")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n[Server] Stopping web server...")
        httpd.server_close()
        print("[Server] Stopped.")

if __name__ == "__main__":
    run()
