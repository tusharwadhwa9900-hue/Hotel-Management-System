from ._anvil_designer import LoginFormTemplate
from anvil import *
import anvil.server

class LoginForm(LoginFormTemplate):
  def __init__(self, **properties):
    # Set Form properties and Data Bindings.
    self.init_components(**properties)
    # Clear fields on load
    self.txt_username.text = ""
    self.txt_password.text = ""

  def btn_login_click(self, **event_args):
    """
    Handles click event for the login button.
    Performs basic validation and contacts the server to check credentials.
    """
    username = self.txt_username.text.strip()
    password = self.txt_password.text
    
    # 1. Validation
    if not username:
      alert("Username is required.", title="Validation Error")
      self.txt_username.focus()
      return
    if not password:
      alert("Password is required.", title="Validation Error")
      self.txt_password.focus()
      return
      
    # 2. Server-side verification
    try:
      success = anvil.server.call('verify_admin', username, password)
      if success:
        # Navigate to the main dashboard form
        open_form('DashboardForm')
      else:
        alert("Invalid Username or Password. Please check your credentials.", title="Access Denied")
        self.txt_password.text = ""
        self.txt_password.focus()
    except Exception as e:
      alert(f"An error occurred during authentication: {str(e)}", title="System Error")
