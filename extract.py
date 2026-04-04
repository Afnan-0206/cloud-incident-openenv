import re
import os

with open(r"c:\Users\hp\Desktop\cloud-operator-env\server\app.py", "r", encoding="utf-8") as f:
    text = f.read()

match = re.search(r'html_content = """(.*?)"""', text, re.DOTALL)
if match:
    html = match.group(1).strip()
    os.makedirs(r"c:\Users\hp\Desktop\cloud-operator-env\server\static", exist_ok=True)
    with open(r"c:\Users\hp\Desktop\cloud-operator-env\server\static\index.html", "w", encoding="utf-8") as out:
        out.write(html)
    print("Extracted Successfully")
else:
    print("Match failed")
