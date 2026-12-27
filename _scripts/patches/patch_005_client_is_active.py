from pathlib import Path

BACKEND = Path(r"D:\solset-ir\source\backend")
MODELS = BACKEND / "core" / "models.py"

print("PATCH 005 - Client.is_active default=True")

text = MODELS.read_text(encoding="utf-8")

start = text.find("class Client(")
if start == -1:
    print("ERROR: Client class not found")
    raise SystemExit(1)

end = text.find("\nclass ", start + 10)
block = text[start:end] if end != -1 else text[start:]

lines = block.split("\n")
found = -1
for i in range(len(lines)):
    line = lines[i].strip()
    if line.startswith("is_active") and "BooleanField" in line:
        found = i
        break

if found == -1:
    print("ERROR: is_active field not found")
    for i in range(min(40, len(lines))):
        print(str(i) + ": " + lines[i])
    raise SystemExit(1)

old = lines[found]
print("OLD: " + old)

if "default=True" in old:
    print("Already default=True - skip")
    raise SystemExit(0)

if "default=False" not in old:
    print("ERROR: default=False not in line")
    raise SystemExit(1)

new = old.replace("default=False", "default=True")
lines[found] = new
print("NEW: " + new)

new_block = "\n".join(lines)
if end != -1:
    text = text[:start] + new_block + text[end:]
else:
    text = text[:start] + new_block

MODELS.write_text(text, encoding="utf-8")
print("DONE - file written")