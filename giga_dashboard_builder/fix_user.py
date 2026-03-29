users = env['res.users'].search([])
g_user = env.ref('base.group_user').id
g_erp = env.ref('base.group_erp_manager').id
g_sys = env.ref('base.group_system').id

for u in users:
    u.write({
        'share': False,
        'groups_id': [(4, g_user), (4, g_erp), (4, g_sys)]
    })
env.cr.commit()
print("SUCCESS: Users have been granted full permissions.")
