from ._anvil_designer import DashboardFormTemplate
from anvil import *
import anvil.server
from datetime import datetime

class DashboardForm(DashboardFormTemplate):
  def __init__(self, **properties):
    # Set Form properties and Data Bindings.
    self.init_components(**properties)
    
    # Set default active tab
    self.active_tab = 1
    self.show_tab(1)
    
    # Initialize dynamic data caches
    self.customers_data = []
    self.rooms_data = []
    self.available_rooms_data = []
    self.active_bookings_data = []
    
    # Load initial data from database
    self.refresh_all_data()

  def show_tab(self, tab_index):
    """
    Simulates showing a specific tab by updating UI visibility.
    """
    self.active_tab = tab_index
    # Set visual active state of tab buttons
    self.btn_tab_customers.role = "secondary" if tab_index != 1 else "primary-color"
    self.btn_tab_rooms.role = "secondary" if tab_index != 2 else "primary-color"
    self.btn_tab_booking.role = "secondary" if tab_index != 3 else "primary-color"
    self.btn_tab_checkout.role = "secondary" if tab_index != 4 else "primary-color"
    
    # Set panels visibility
    self.panel_customers.visible = (tab_index == 1)
    self.panel_rooms.visible = (tab_index == 2)
    self.panel_booking.visible = (tab_index == 3)
    self.panel_checkout.visible = (tab_index == 4)

  def refresh_all_data(self):
    """
    Fetches latest data from server modules and refreshes UI components.
    """
    try:
      # Retrieve data from server module callables
      self.customers_data = anvil.server.call('get_customers')
      self.rooms_data = anvil.server.call('get_rooms')
      self.available_rooms_data = anvil.server.call('get_available_rooms')
      self.active_bookings_data = anvil.server.call('get_active_bookings')
      
      # 1. Update Customers Grid
      self.grid_customers.items = self.customers_data
      
      # 2. Update Rooms Grid
      self.grid_rooms.items = self.rooms_data
      
      # 3. Update Dropdowns in Booking Engine Tab
      self.dd_booking_customer.items = [(c['name'] + " (ID: " + c['id_number'] + ")", c) for c in self.customers_data]
      self.dd_booking_room.items = [(f"Room {r['room_number']} ({r['room_type']}) - ${r['price']}/night", r) for r in self.available_rooms_data]
      
      # 4. Update Dropdowns in Checkout Tab
      self.dd_checkout_booking.items = [(f"Room {b['room']['room_number']} for {b['customer']['name']} (${b['total_cost']:.2f})", b) for b in self.active_bookings_data]
      
      # Reset cost calculations and fields
      self.update_booking_cost()
    except Exception as e:
      alert(f"Failed to fetch data from database: {str(e)}", title="Connection Error")

  # --- TAB NAV ACTIONS ---
  def btn_tab_customers_click(self, **event_args):
    self.show_tab(1)
    self.refresh_all_data()

  def btn_tab_rooms_click(self, **event_args):
    self.show_tab(2)
    self.refresh_all_data()

  def btn_tab_booking_click(self, **event_args):
    self.show_tab(3)
    self.refresh_all_data()

  def btn_tab_checkout_click(self, **event_args):
    self.show_tab(4)
    self.refresh_all_data()

  # --- TAB 1: CUSTOMERS REGISTRY ---
  def btn_customer_save_click(self, **event_args):
    name = self.txt_customer_name.text.strip()
    mobile = self.txt_customer_mobile.text.strip()
    id_number = self.txt_customer_id.text.strip()
    
    # Validate inputs
    if not name:
      alert("Full Name is required.", title="Validation Error")
      self.txt_customer_name.focus()
      return
    if not mobile:
      alert("Mobile number is required.", title="Validation Error")
      self.txt_customer_mobile.focus()
      return
    if not id_number:
      alert("ID Number is required.", title="Validation Error")
      self.txt_customer_id.focus()
      return
      
    try:
      # Save to app_tables.customers via ServerModule
      anvil.server.call('add_customer', name, mobile, id_number)
      alert("Customer registered successfully!", title="Success")
      
      # Clear fields
      self.txt_customer_name.text = ""
      self.txt_customer_mobile.text = ""
      self.txt_customer_id.text = ""
      
      # Refresh grids/dropdowns
      self.refresh_all_data()
    except Exception as e:
      alert(str(e), title="Registration Failed")

  def btn_customer_delete_click(self, customer_row, **event_args):
    """
    Triggered when user clicks the delete button next to a customer in the DataGrid.
    """
    confirm_delete = confirm(f"Are you sure you want to delete guest {customer_row['name']}? This will also remove any bookings associated with them.")
    if confirm_delete:
      try:
        anvil.server.call('delete_customer', customer_row)
        alert("Customer deleted successfully.", title="Deleted")
        self.refresh_all_data()
      except Exception as e:
        alert(f"Failed to delete customer: {str(e)}", title="Error")

  # --- TAB 2: ROOM CONFIGURATION ---
  def btn_room_save_click(self, **event_args):
    room_number = self.txt_room_number.text.strip()
    room_type = self.dd_room_type.selected_value
    price = self.txt_room_price.text
    
    # Validate inputs
    if not room_number:
      alert("Room Number is required.", title="Validation Error")
      self.txt_room_number.focus()
      return
    if not room_type:
      alert("Please select a Room Type.", title="Validation Error")
      return
    if price is None or str(price).strip() == "":
      alert("Price per Night is required.", title="Validation Error")
      self.txt_room_price.focus()
      return
      
    try:
      price_val = float(price)
      if price_val <= 0:
        alert("Price must be a positive number.", title="Validation Error")
        self.txt_room_price.focus()
        return
    except ValueError:
      alert("Price must be a valid decimal number.", title="Validation Error")
      self.txt_room_price.focus()
      return
      
    try:
      # Add room via ServerModule
      anvil.server.call('add_room', room_number, room_type, price_val)
      alert(f"Room {room_number} ({room_type}) added successfully!", title="Success")
      
      # Clear fields
      self.txt_room_number.text = ""
      self.dd_room_type.selected_value = None
      self.txt_room_price.text = ""
      
      # Refresh grids/dropdowns
      self.refresh_all_data()
    except Exception as e:
      alert(str(e), title="Room Creation Failed")

  # --- TAB 3: DYNAMIC BOOKING ENGINE ---
  def update_booking_cost(self):
    """
    Automatically calculates the total cost based on the nights stayed.
    Called when room dropdown, check-in, or check-out values change.
    """
    customer = self.dd_booking_customer.selected_value
    room = self.dd_booking_room.selected_value
    check_in = self.dp_check_in.date
    check_out = self.dp_check_out.date
    
    if not room or not check_in or not check_out:
      self.lbl_booking_nights.text = "0 nights"
      self.lbl_booking_total.text = "$0.00"
      return
      
    try:
      # Perform stay calculations in python logic
      delta = check_out - check_in
      nights = delta.days
      
      if nights <= 0:
        self.lbl_booking_nights.text = "Invalid dates"
        self.lbl_booking_total.text = "$0.00"
        return
        
      total_cost = anvil.server.call('calculate_booking_cost', room['price'], check_in, check_out)
      self.lbl_booking_nights.text = f"{nights} night(s)"
      self.lbl_booking_total.text = f"${total_cost:.2f}"
    except Exception as e:
      self.lbl_booking_nights.text = "Error"
      self.lbl_booking_total.text = "$0.00"

  def dp_check_in_change(self, **event_args):
    self.update_booking_cost()

  def dp_check_out_change(self, **event_args):
    self.update_booking_cost()

  def dd_booking_room_change(self, **event_args):
    self.update_booking_cost()

  def btn_book_room_click(self, **event_args):
    customer = self.dd_booking_customer.selected_value
    room = self.dd_booking_room.selected_value
    check_in = self.dp_check_in.date
    check_out = self.dp_check_out.date
    
    # Input validation
    if not customer:
      alert("Please select a Customer.", title="Validation Error")
      return
    if not room:
      alert("Please select an Available Room.", title="Validation Error")
      return
    if not check_in:
      alert("Please select a Check-In Date.", title="Validation Error")
      return
    if not check_out:
      alert("Please select a Check-Out Date.", title="Validation Error")
      return
      
    if check_out <= check_in:
      alert("Check-Out Date must be after Check-In Date.", title="Validation Error")
      return
      
    try:
      # Calculate total cost
      total_cost = anvil.server.call('calculate_booking_cost', room['price'], check_in, check_out)
      
      # Submit booking to database
      anvil.server.call('create_booking', customer, room, check_in, check_out, total_cost)
      alert(f"Booking confirmed for room {room['room_number']}!", title="Booking Successful")
      
      # Reset booking fields
      self.dd_booking_customer.selected_value = None
      self.dd_booking_room.selected_value = None
      self.dp_check_in.date = None
      self.dp_check_out.date = None
      self.lbl_booking_nights.text = "0 nights"
      self.lbl_booking_total.text = "$0.00"
      
      # Refresh grids/dropdowns
      self.refresh_all_data()
    except Exception as e:
      alert(str(e), title="Booking Failed")

  # --- TAB 4: AUTOMATED CHECKOUT & BILLING ---
  def dd_checkout_booking_change(self, **event_args):
    booking = self.dd_checkout_booking.selected_value
    if not booking:
      self.txt_invoice_display.text = ""
      return
      
    # Pre-display active booking info
    customer = booking['customer']
    room = booking['room']
    check_in_str = booking['check_in'].strftime("%Y-%m-%d") if hasattr(booking['check_in'], 'strftime') else str(booking['check_in'])
    check_out_str = booking['check_out'].strftime("%Y-%m-%d") if hasattr(booking['check_out'], 'strftime') else str(booking['check_out'])
    
    preview_txt = f"Booking Preview:\n-----------------\nGuest Name: {customer['name']}\nRoom No: {room['room_number']} ({room['room_type']})\nStay Period: {check_in_str} to {check_out_str}\nTotal Price: ${booking['total_cost']:.2f}\nStatus: Active"
    self.txt_invoice_display.text = preview_txt

  def btn_process_checkout_click(self, **event_args):
    booking = self.dd_checkout_booking.selected_value
    if not booking:
      alert("Please select a booking to process checkout.", title="Validation Error")
      return
      
    try:
      # Process checkout on database, free room, compile receipt
      invoice_text = anvil.server.call('process_checkout', booking)
      
      # Render text invoice receipt in Multiline TextBox
      self.txt_invoice_display.text = invoice_text
      alert(f"Checkout completed successfully for Room {booking['room']['room_number']}!", title="Checkout Success")
      
      # Refresh database state
      self.refresh_all_data()
      self.dd_checkout_booking.selected_value = None
    except Exception as e:
      alert(f"Checkout failed: {str(e)}", title="Checkout Error")

  def btn_logout_click(self, **event_args):
    """
    Log out and return to the LoginForm screen.
    """
    open_form('LoginForm')
