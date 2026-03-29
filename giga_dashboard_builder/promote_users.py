# Simple internal user promote
print("Starting promotion...")
users = env['res.users'].search([])
print(f"Found {len(users)} users.")
users.write({'share': False})

# Add to core groups via the groups model to avoid some res.users validation
g_user = env.ref('base.group_user')
g_erp = env.ref('base.group_erp_manager')
g_sys = env.ref('base.group_system')

for group in [g_user, g_erp, g_sys]:
    print(f"Adding all users to {group.name}...")
    group.users = [(4, u.id) for u in users]

env.cr.commit()
print("PROMOTION SUCCESSFUL")
