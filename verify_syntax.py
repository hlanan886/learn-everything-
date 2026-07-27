import ast
import sys

# Check app.py syntax
try:
    with open('learning_ext/app.py') as f:
        ast.parse(f.read())
    print("app.py: Syntax OK")
except SyntaxError as e:
    print(f"app.py: Syntax Error: {e}")
    sys.exit(1)

# Check that files exist
import os
for f in ['learning_ext/assets/state_persist.js', 'learning_ext/assets/markmap-init.js']:
    if os.path.exists(f):
        print(f"{f}: exists ({os.path.getsize(f)} bytes)")
    else:
        print(f"{f}: MISSING!")
        sys.exit(1)

print("All checks passed!")
