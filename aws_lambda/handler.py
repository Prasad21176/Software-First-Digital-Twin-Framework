"""AWS Lambda: AWS IoT Core rule -> validate -> DynamoDB.

IoT Core rule SQL (example):   SELECT *, timestamp() AS ts_ms FROM 'bisc/+/telemetry'
Lambda env var:                TABLE_NAME  (default bisc_sensor_readings)
DynamoDB table keys:           chip_uid (String, partition)  +  ts_ms (Number, sort)

Payload example:
  {"chip_uid":"0x7F3901","ts_ms":1789331760000,"accel_g":5.04,"gyro_dps":181.2,
   "temp_delta_c":0.69,"pressure_pa":512,"humidity_delta":24.8}
"""
import json
import os
import time
from decimal import Decimal

import boto3

BOUNDS = {"accel_g": (0, 60), "gyro_dps": (0, 2500), "temp_delta_c": (-5, 5),
          "pressure_pa": (-200, 5000), "humidity_delta": (-100, 100)}


class ValidationError(ValueError):
    pass


def validate(event: dict) -> dict:
    uid = event.get("chip_uid")
    if not isinstance(uid, str) or not (3 <= len(uid) <= 16):
        raise ValidationError("chip_uid missing or invalid")
    item = {"chip_uid": uid, "ts_ms": int(event.get("ts_ms") or time.time() * 1000)}
    for key, (lo, hi) in BOUNDS.items():
        v = event.get(key)
        if not isinstance(v, (int, float)) or isinstance(v, bool) or not (lo <= v <= hi):
            raise ValidationError(f"{key} missing or out of range [{lo}, {hi}]")
        item[key] = Decimal(str(v))          # DynamoDB needs Decimal, not float
    return item


def lambda_handler(event, context=None):
    table = boto3.resource("dynamodb").Table(os.environ.get("TABLE_NAME", "bisc_sensor_readings"))
    try:
        item = validate(event if isinstance(event, dict) else json.loads(event))
    except (ValidationError, ValueError) as e:
        return {"statusCode": 400, "body": json.dumps({"error": str(e)})}
    table.put_item(Item=item)
    return {"statusCode": 200, "body": json.dumps({"stored": item["chip_uid"], "ts_ms": item["ts_ms"]})}
