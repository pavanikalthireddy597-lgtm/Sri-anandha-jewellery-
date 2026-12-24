import os
import boto3
from boto3.dynamodb.conditions import Attr
from dotenv import load_dotenv

load_dotenv()

class Dynamo:
    def __init__(self):
        region = os.getenv("AWS_REGION", "ap-south-1")
        endpoint = os.getenv("DYNAMODB_ENDPOINT_URL") or None
        self.resource = boto3.resource("dynamodb", region_name=region, endpoint_url=endpoint)

    def table(self, name):
        return self.resource.Table(name)

    def put(self, table, item):
        self.table(table).put_item(Item=item)

    def get(self, table, key_name, key):
        return self.table(table).get_item(Key={key_name: key}).get("Item")

    def scan(self, table, filter_expression=None):
        t = self.table(table)
        args = {}
        if filter_expression is not None:
            args["FilterExpression"] = filter_expression
        response = t.scan(**args)
        items = response.get("Items", [])
        while response.get("LastEvaluatedKey"):
            args["ExclusiveStartKey"] = response["LastEvaluatedKey"]
            response = t.scan(**args)
            items.extend(response.get("Items", []))
        return items

    def delete(self, table, key_name, key):
        self.table(table).delete_item(Key={key_name: key})

db = Dynamo()
