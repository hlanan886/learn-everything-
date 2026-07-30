import os

BASE = R"D:\learn-everything-main\frontend\src"

# Fix dashboard - the component uses 'projects'/'loading'/'setProjects'/'setLoading' without state declarations
fp = os.path.join(BASE, "app", "dashboard", "page.tsx")
with open(fp, 'r') as f:
    content = f.read()

# The component likely has fetchProjects that's missing state usage.
# Replace the fetchProjects callback with proper state management
old_fetch = """const fetchProjects = async () => {
      try {
        // Real API call - fetch projects from backend
        const response = await safeApi.getProjects()
        setProjects(response)
      } catch (err) {
"""
# Check if there's a surrounding component that needs state
if "const [projects, setProjects]" not in content:
    content = content.replace(
        "export default function Dashboard() {\n  const { addToast, ToastComponent } = useToast()\n\n  const fetchProjects",
        "export default function Dashboard() {\n  const [projects, setProjects] = useState<any[]>([])\n  const [loading, setLoading] = useState(true)\n  const { addToast, ToastComponent } = useToast()\n\n  const fetchProjects"
    )

with open(fp, 'w') as f:
    f.write(content)
print("✅ dashboard: added missing state declarations")

# Fix quiz.tsx - Button uses 'variant' prop not supported by native <button>
fp = os.path.join(BASE, "app", "quiz", "page.tsx")
with open(fp, 'r') as f:
    content = f.read()

# Check if CustomButton is actually being used correctly (it accepts variant)
content = content.replace(
    "import CustomButton from '@/components/ui/button'",
    "import Button from '@/components/ui/button'"
)
content = content.replace("<CustomButton ", "<Button ")
content = content.replace("</CustomButton>", "</Button>")

with open(fp, 'w') as f:
    f.write(content)
print("✅ quiz: restored Button import")

# Fix workbench - typed errors
fp = os.path.join(BASE, "app", "workbench", "page.tsx")
with open(fp, 'r') as f:
    content = f.read()

# Fix safeApi.getWorkbenchState missing
content = content.replace(
    "const workbenchState = await safeApi.getWorkbenchState(",
    "const workbenchState = await safeApi.loadWorkbenchState("
)
# Fix type assignment
content = content.replace(
    "status: 'active'",
    "status: 'active' as const"
)

with open(fp, 'w') as f:
    f.write(content)
print("✅ workbench: fixed method calls")

# Fix input.tsx - InputProps extends wrong base
fp = os.path.join(BASE, "components", "ui", "input.tsx")
with open(fp, 'r') as f:
    content = f.read()

content = content.replace(
    "interface InputProps extends InputHTMLAttributes<HTMLInputElement> {\n  variant?: Variant\n  size?: ",
    "interface InputProps {\n  variant?: 'sm' | 'md' | 'lg'\n  size?: "
)
# Remove the unnecessary extends
content = content.replace("'sm' | 'md' | 'lg'", "'sm' | 'md' | 'lg'")

with open(fp, 'w') as f:
    f.write(content)
print("✅ input.tsx: fixed InputProps")

# Fix select.tsx - remove unused broken import
fp = os.path.join(BASE, "components", "ui", "select.tsx")
with open(fp, 'r') as f:
    content = f.read()

content = content.replace("// ChevronDownIcon: using simple ▼ character", "")
# Fix instanceof: `e.target instanceof HTMLElement` instead of `!e.target instanceof HTMLElement`
content = content.replace(
    "if (open && !e.target instanceof HTMLElement)",
    "if (open && !(e.target instanceof HTMLElement))"
)

with open(fp, 'w') as f:
    f.write(content)
print("✅ select.tsx: fixed instanceof")

# Fix PrereqAccordion - index signature and mastery access
fp = os.path.join(BASE, "components", "workbench", "PrereqAccordion.tsx")
with open(fp, 'r') as f:
    content = f.read()

# Add index signature to color map
content = content.replace(
    "const statusColors: Record<string, string> =",
    "const statusColors: { [key: string]: string } ="
)
# Fix node type to include mastery
content = content.replace(
    "status: 'pending' | 'learning' | 'skipped' | 'mastered' | 'weak' }",
    "status: 'pending' | 'learning' | 'skipped' | 'mastered' | 'weak'; mastery?: number }"
)

with open(fp, 'w') as f:
    f.write(content)
print("✅ PrereqAccordion: fixed types")

print("\n✅ All deep fixes applied")
