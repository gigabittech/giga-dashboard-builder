print("--- USER LIST ---")
for user in env['res.users'].search([]):
    print(f"ID: {user.id} | Login: {user.login} | Name: {user.name} | Share: {user.share}")
    print(f"Groups IDs: {user.groups_id.ids}")
print("--- MODEL FIELDS ---")
print(f"res.users fields: {[f for f in env['res.users']._fields if 'group' in f]}")
