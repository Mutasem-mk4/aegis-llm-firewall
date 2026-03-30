import re
from passlib.context import CryptContext

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
real_hash = pwd_context.hash("password123")

with open("app/core/config.py", "r") as f:
    content = f.read()

content = re.sub(r'ADMIN_PASSWORD_HASH:\s*str = ".*"', f'ADMIN_PASSWORD_HASH: str = "{real_hash}"', content)

with open("app/core/config.py", "w") as f:
    f.write(content)

print(f"SUCCESS: Injected real hash {real_hash[:10]}... into config.py")
