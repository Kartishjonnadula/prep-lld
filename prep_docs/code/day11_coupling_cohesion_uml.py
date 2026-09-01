"""Auto-extracted runnable code from day11_coupling_cohesion_uml.md.
Source of truth is the lesson markdown; this is for hands-on running.
"""

class OrderManager:
    def __init__(self):
        self.db = MySQLDatabase()               # common/content coupling
    def process(self, order, mode):             # control coupling via mode
        if mode == "online":
            self.send_email(order)
            self.charge_card(order)
        elif mode == "store":
            self.print_receipt(order)
        self.db.conn.execute(f"INSERT ...")     # content coupling: reaches into db.conn
        self.update_inventory(order)
        self.log(order)
    def send_email(self, o): ...
    def charge_card(self, o): ...
    def print_receipt(self, o): ...
    def update_inventory(self, o): ...
    def log(self, o): ...
