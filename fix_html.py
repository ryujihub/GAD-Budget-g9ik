import os, re

templates_dir = r'c:\Users\Administrator\GAD-Budget\templates'
static_css = r'c:\Users\Administrator\GAD-Budget\static\style.css'

# Append extracted <style> blocks
styles_to_append = []

# 1. Process files for <style> tags
for fname in os.listdir(templates_dir):
    if not fname.endswith('.html'): continue
    path = os.path.join(templates_dir, fname)
    with open(path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Extract <style> ... </style>
    style_blocks = re.findall(r'<style>(.*?)</style>', content, re.DOTALL | re.IGNORECASE)
    if style_blocks:
        for block in style_blocks:
            styles_to_append.append(f'/* Extracted from {fname} */\n' + block.strip() + '\n')
        
    content = re.sub(r'<style>.*?</style>', '', content, flags=re.DOTALL | re.IGNORECASE)
    
    with open(path, 'w', encoding='utf-8') as f:
        f.write(content)

if styles_to_append:
    with open(static_css, 'a', encoding='utf-8') as f:
        f.write('\n' + '\n'.join(styles_to_append))

# 2. Add titles and placeholders to form inputs to fix accessibility
def fix_input(match):
    tag = match.group(0)
    
    if tag.endswith('/>'):
        insert_pos = tag.rfind('/>')
    else:
        insert_pos = tag.rfind('>')

    m_name = re.search(r'name="([^"]+)"', tag, re.IGNORECASE)
    m_type = re.search(r'type="([^"]+)"', tag, re.IGNORECASE)
    
    name = "Input"
    if m_name:
        name = m_name.group(1).replace('_', ' ').title()
    elif m_type:
        name = m_type.group(1).title() + " Input"

    if 'title=' not in tag:
        tag = tag[:insert_pos] + f' title="{name}"' + tag[insert_pos:]
    if 'placeholder=' not in tag and ('type="hidden"' not in tag and 'type="checkbox"' not in tag and 'type="radio"' not in tag):
        tag = tag[:insert_pos] + f' placeholder="{name}"' + tag[insert_pos:]
    return tag

def fix_select(match):
    tag = match.group(0)
    
    if tag.endswith('/>'):
        insert_pos = tag.rfind('/>')
    else:
        insert_pos = tag.rfind('>')

    m_name = re.search(r'name="([^"]+)"', tag, re.IGNORECASE)
    name = "Select"
    if m_name:
        name = m_name.group(1).replace('_', ' ').title()

    if 'title=' not in tag:
        tag = tag[:insert_pos] + f' title="{name}"' + tag[insert_pos:]
    return tag

for fname in os.listdir(templates_dir):
    if not fname.endswith('.html'): continue
    path = os.path.join(templates_dir, fname)
    with open(path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # fix inputs
    content = re.sub(r'<input\b[^>]*>', fix_input, content, flags=re.IGNORECASE)
    # fix selects
    content = re.sub(r'<select\b[^>]*>', fix_select, content, flags=re.IGNORECASE)
    
    # fix button in tables.html
    if fname == 'tables.html':
        content = content.replace('<button class="btn btn-primary flex-grow-1">Apply filters</button>', 
                                  '<button type="submit" class="btn btn-primary flex-grow-1">Apply filters</button>')
    
    if fname == 'login.html':
        content = content.replace('id="togglePassword"',
                                  'id="togglePassword" title="Toggle Password Visibility"')
    
    with open(path, 'w', encoding='utf-8') as f:
        f.write(content)

print('Accessibility fixes applied')
