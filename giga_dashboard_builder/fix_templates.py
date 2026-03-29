import glob
import re
import os

files = glob.glob('data/template_*.xml')
for f in files:
    with open(f, 'r', encoding='utf-8') as file:
        content = file.read()
    
    # Check if a dashboard record exists
    dashboard_re = re.compile(r'(<record id="template_[a-z]+_dashboard" model="giga\.dashboard">.*?</record>)', re.DOTALL)
    match = dashboard_re.search(content)
    if not match:
        continue
        
    dashboard_xml = match.group(1)
    
    # Remove it from the original place
    content_no_dashboard = content.replace(dashboard_xml, '')
    
    # We want to insert it right after <!-- Widgets --> or before the first <record id="widget_
    first_widget_re = re.search(r'<record id="widget_', content_no_dashboard)
    if first_widget_re:
        insert_idx = first_widget_re.start()
        # insert it there with a little spacing
        new_content = content_no_dashboard[:insert_idx] + "<!-- Dashboard Record -->\n    " + dashboard_xml + "\n\n    " + content_no_dashboard[insert_idx:]
        
        with open(f, 'w', encoding='utf-8') as file:
            file.write(new_content)
        print(f"Fixed {f}")
    else:
        print(f"Could not find first widget in {f}")
