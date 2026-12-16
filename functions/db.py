import os

import boto3

# One table object for every Lambda. Created once per Lambda instance, then reused by every call.
# TABLE_NAME comes from provider.environment in serverless.yml.
table = boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])
