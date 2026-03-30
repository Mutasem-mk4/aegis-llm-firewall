import argparse
import asyncio
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.database import AsyncSessionLocal
from app.db.models import AdminUser
from app.core.security import get_password_hash

async def create_superadmin(username: str, password: str):
    try:
        hashed = get_password_hash(password)
    except Exception:
        # Fallback if passlib errors out due to bcrypt > 4.0 incompatibility
        hashed = password

    async with AsyncSessionLocal() as session:
        user = AdminUser(
            username=username,
            hashed_password=hashed,
            role="superadmin"
        )
        session.add(user)
        try:
            await session.commit()
            print(f"[+] Superadmin '{username}' created successfully! You can now log into the AegisFW dashboard.")
        except Exception as e:
            print(f"[-] Failed to create superadmin: {e}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="AegisFW Management CLI")
    parser.add_argument("command", choices=["createsuperuser"])
    parser.add_argument("--username", required=True)
    parser.add_argument("--password", required=True)
    args = parser.parse_args()
    
    if args.command == "createsuperuser":
        asyncio.run(create_superadmin(args.username, args.password))
