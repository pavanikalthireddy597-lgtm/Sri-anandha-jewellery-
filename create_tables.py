import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from dotenv import load_dotenv
import boto3
load_dotenv()
region = os.getenv("AWS_REGION", "ap-south-1")
endpoint = os.getenv("DYNAMODB_ENDPOINT_URL") or None
ddb = boto3.client("dynamodb", region_name=region, endpoint_url=endpoint)

tables = {
    "Users": ("email", "S"),
    "Products": ("product_id", "S"),
    "Wishlists": ("email", "S"),
    "Carts": ("email", "S"),
    "Coupons": ("coupon_id", "S"),
    "Orders": ("order_id", "S"),
}
existing = ddb.list_tables()["TableNames"]
for name, (key, typ) in tables.items():
    if name in existing:
        print(f"{name}: already exists")
        continue
    ddb.create_table(
        TableName=name,
        KeySchema=[{"AttributeName": key, "KeyType": "HASH"}],
        AttributeDefinitions=[{"AttributeName": key, "AttributeType": typ}],
        BillingMode="PAY_PER_REQUEST",
    )
    print(f"Creating {name}...")
    ddb.get_waiter("table_exists").wait(TableName=name)
print("All tables are ready.")
