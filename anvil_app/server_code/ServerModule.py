import anvil.server
from anvil.tables import app_tables
import anvil.users
from datetime import datetime

# 1. Secure Admin Authentication Panel
@anvil.server.callable
def verify_admin(username, password):
    """
    Verifies the admin credentials.
    Default credentials: admin / admin123
    """
    if username == "admin" and password == "admin123":
        return True
    return False

# 2. Customers Registry CRUD
@anvil.server.callable
def add_customer(name, mobile, id_number):
    """
    Adds a new customer to the database.
    """
    if not name or not mobile or not id_number:
        raise ValueError("Name, Mobile, and ID Number are required.")
    
    # Check if customer already exists (optional, but good practice)
    existing = app_tables.customers.get(id_number=id_number)
    if existing:
        raise ValueError(f"Customer with ID Number '{id_number}' already exists.")
        
    new_customer = app_tables.customers.add_row(
        name=name,
        mobile=mobile,
        id_number=id_number
    )
    return new_customer

@anvil.server.callable
def get_customers():
    """
    Retrieves all customers.
    """
    return app_tables.customers.search()

@anvil.server.callable
def delete_customer(customer_row):
    """
    Deletes a guest from the customers table.
    """
    if customer_row is not None:
        # Delete any bookings associated with this customer first to avoid orphaned records
        bookings = app_tables.bookings.search(customer=customer_row)
        for booking in bookings:
            # If the room is currently booked by this customer, free the room
            if booking['status'] == 'Active':
                room = booking['room']
                room['status'] = 'Available'
            booking.delete()
        customer_row.delete()
        return True
    return False

# 3. Room Configuration CRUD
@anvil.server.callable
def add_room(room_number, room_type, price):
    """
    Adds a new room configuration.
    """
    if not room_number or not room_type or price is None:
        raise ValueError("Room Number, Room Type, and Price per Night are required.")
    
    # Check if room already exists
    existing = app_tables.rooms.get(room_number=room_number)
    if existing:
        raise ValueError(f"Room Number '{room_number}' already exists.")
        
    try:
        price_val = float(price)
        if price_val <= 0:
            raise ValueError("Price per night must be greater than zero.")
    except ValueError:
        raise ValueError("Price per night must be a valid number.")

    new_room = app_tables.rooms.add_row(
        room_number=room_number,
        room_type=room_type,
        price=price_val,
        status="Available"
    )
    return new_room

@anvil.server.callable
def get_rooms():
    """
    Retrieves all rooms.
    """
    return app_tables.rooms.search()

@anvil.server.callable
def get_available_rooms():
    """
    Retrieves rooms that are currently available.
    """
    return app_tables.rooms.search(status="Available")

# 4. Dynamic Booking Engine
@anvil.server.callable
def calculate_booking_cost(room_price, check_in_date, check_out_date):
    """
    Calculates total cost based on the room price and stay duration.
    Dates are passed as datetime objects or date strings.
    """
    if not check_in_date or not check_out_date:
        return 0.0
    
    # Convert from string if passed as string (e.g. from local simulator API)
    if isinstance(check_in_date, str):
        check_in_date = datetime.strptime(check_in_date, "%Y-%m-%d").date()
    if isinstance(check_out_date, str):
        check_out_date = datetime.strptime(check_out_date, "%Y-%m-%d").date()
        
    if hasattr(check_in_date, 'date'):  # in case datetime objects are sent
        check_in_date = check_in_date.date()
    if hasattr(check_out_date, 'date'):
        check_out_date = check_out_date.date()

    delta = check_out_date - check_in_date
    nights = delta.days
    
    if nights <= 0:
        return 0.0
        
    return float(room_price) * nights

@anvil.server.callable
def create_booking(customer_row, room_row, check_in_date, check_out_date, total_cost):
    """
    Creates a new booking record, and marks the selected room as 'Booked'.
    """
    if not customer_row or not room_row or not check_in_date or not check_out_date:
        raise ValueError("Missing booking details. Customer, Room, Check-in, and Check-out are required.")
    
    # Verify room is still available
    if room_row['status'] != 'Available':
        raise ValueError(f"Room {room_row['room_number']} is no longer available.")
        
    # Convert dates if necessary
    if isinstance(check_in_date, str):
        check_in_date = datetime.strptime(check_in_date, "%Y-%m-%d").date()
    if isinstance(check_out_date, str):
        check_out_date = datetime.strptime(check_out_date, "%Y-%m-%d").date()

    # Double check total cost
    calculated_cost = calculate_booking_cost(room_row['price'], check_in_date, check_out_date)
    if calculated_cost <= 0:
        raise ValueError("Check-out date must be after Check-in date.")

    # Create the booking
    booking = app_tables.bookings.add_row(
        customer=customer_row,
        room=room_row,
        check_in=check_in_date,
        check_out=check_out_date,
        total_cost=calculated_cost,
        status="Active"
    )
    
    # Update room status to Booked
    room_row['status'] = "Booked"
    
    return booking

@anvil.server.callable
def get_active_bookings():
    """
    Retrieves all bookings that are currently Active.
    """
    return app_tables.bookings.search(status="Active")

# 5. Automated Checkout & Billing
@anvil.server.callable
def process_checkout(booking_row):
    """
    Processes the checkout:
    1. Sets the booking status to 'Checked Out'.
    2. Sets the room status back to 'Available'.
    3. Generates a cleanly formatted text invoice receipt.
    """
    if not booking_row:
        raise ValueError("No booking record selected.")
        
    customer = booking_row['customer']
    room = booking_row['room']
    
    # Verify relationships are loaded
    if not customer or not room:
        raise ValueError("Invalid booking: Customer or Room relationship is missing.")
        
    check_in = booking_row['check_in']
    check_out = booking_row['check_out']
    total_cost = booking_row['total_cost']
    
    # Format dates
    check_in_str = check_in.strftime("%Y-%m-%d") if hasattr(check_in, 'strftime') else str(check_in)
    check_out_str = check_out.strftime("%Y-%m-%d") if hasattr(check_out, 'strftime') else str(check_out)
    
    # Calculate nights
    if isinstance(check_in, str):
        c_in = datetime.strptime(check_in, "%Y-%m-%d").date()
        c_out = datetime.strptime(check_out, "%Y-%m-%d").date()
    else:
        c_in = check_in.date() if hasattr(check_in, 'date') else check_in
        c_out = check_out.date() if hasattr(check_out, 'date') else check_out
    
    nights = (c_out - c_in).days
    if nights <= 0:
        nights = 1

    # 1. Update booking status
    booking_row['status'] = "Checked Out"
    
    # 2. Update room status to Available
    room['status'] = "Available"
    
    # 3. Generate Invoice Receipt Text
    receipt_border = "=" * 45
    invoice = f"""{receipt_border}
             GRAND HORIZON HOTEL
               INVOICE / RECEIPT
{receipt_border}
Invoice Date:  {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
Customer Name: {customer['name']}
Mobile No:     {customer['mobile']}
ID Number:     {customer['id_number']}
---------------------------------------------
Room Number:   {room['room_number']}
Room Type:     {room['room_type']}
Price/Night:   ${room['price']:.2f}
Check-In:      {check_in_str}
Check-Out:     {check_out_str}
Nights Stayed: {nights}
---------------------------------------------
TOTAL AMOUNT:  ${total_cost:.2f}
STATUS:        PAID & CHECKED OUT
{receipt_border}
        Thank you for staying with us!
{receipt_border}"""

    return invoice
