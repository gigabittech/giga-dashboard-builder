# Ultimate diagnostic script for Odoo 19
print("--- RES.USERS ---")
try:
    print(f"RES.USERS FIELDS: {list(env['res.users']._fields.keys())}")
except Exception as e:
    print(f"FAILED RES.USERS: {e}")

print("--- RES.GROUPS ---")
try:
    print(f"RES.GROUPS FIELDS: {list(env['res.groups']._fields.keys())}")
except Exception as e:
    print(f"FAILED RES.GROUPS: {e}")

print("--- MODULE STATUS ---")
try:
    m = env['ir.module.module'].search([('name', '=', 'giga_dashboard_builder')])
    print(f"GIGA MODULE STATE: {m.state if m else 'NOT FOUND'}")
except Exception as e:
    print(f"FAILED MODULE SEARCH: {e}")
