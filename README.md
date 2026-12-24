# Sri Anandha Jewelers

Flask + Amazon DynamoDB demo store.

## Local setup (Windows 11 / VS Code)
1. Install Python 3.11+ and VS Code.
2. Open this folder in VS Code.
3. In Terminal (PowerShell):
   ```powershell
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1
   python -m pip install -r requirements.txt
   Copy-Item .env.example .env
   ```
4. Edit `.env`; set a long random `FLASK_SECRET_KEY`, region and admin email.
5. Configure AWS credentials locally using `aws configure` (install AWS CLI first), or use an AWS profile with permission to DynamoDB. Never put AWS keys in `.env` or source code.
6. Create DynamoDB tables and sample products:
   ```powershell
   python scripts\create_tables.py
   python scripts\seed_products.py
   ```
7. Run:
   ```powershell
   python app.py
   ```
8. Open http://127.0.0.1:5000

## Tables
The setup script creates Users, Products, Wishlists, Carts, Coupons, Orders.
For a small learning project, tables use simple partition keys and scan operations in a few admin/catalog views. For production, add indexes, pagination, backups, monitoring and stricter access policies.

## Admin
The email matching `ADMIN_EMAIL` in `.env` receives the admin role at registration. Set this to an email you control before registering that account. Do not expose admin registration publicly.

## Important
- This is an educational starter, not a payment processor. Checkout records an order but does not charge a card.
- Do not collect card numbers. Integrate a compliant payment provider server-side if real payments are needed.
- Use HTTPS, a strong secret, secure cookies, rate limiting, email verification, backups and a least-privilege EC2 IAM role before public launch.
- For EC2, attach an instance profile role with only the required DynamoDB actions on these tables. Do not configure access keys on the server.
