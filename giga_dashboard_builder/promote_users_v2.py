# Promote all users to Internal User with Dashboard Manager rights
# Odoo 19 uses 'group_ids' and exclusive groups check
print("Starting promotion with Odoo 19 compatibility...")

portal_group = env.ref('base.group_portal')
internal_group = env.ref('base.group_user')
manager_group = env.ref('giga_dashboard_builder.group_giga_dashboard_manager')

users = env['res.users'].search([('login', '!=', 'admin')])
# Admin is usually safe, but let's do all
users |= env['res.users'].browse(2)

for u in users:
    print(f"Fixing user: {u.login}")
    # Remove from Portal, add to Internal + Giga Manager
    u.write({
        'share': False,
        'group_ids': [
            (3, portal_group.id), 
            (4, internal_group.id), 
            (4, manager_group.id),
            (4, env.ref('base.group_erp_manager').id),
            (4, env.ref('base.group_system').id)
        ]
    })

env.cr.commit()
print("PROMOTION SUCCESSFUL: ALL USERS HAVE BACKEND ACCESS.")
