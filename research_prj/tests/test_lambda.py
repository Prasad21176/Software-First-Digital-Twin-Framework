import os
import boto3
from moto import mock_aws


def _table():
    os.environ.update({"AWS_DEFAULT_REGION": "us-east-1", "AWS_ACCESS_KEY_ID": "x", "AWS_SECRET_ACCESS_KEY": "x", "TABLE_NAME": "bisc_sensor_readings"})
    ddb = boto3.resource("dynamodb")
    return ddb.create_table(TableName="bisc_sensor_readings",
                            KeySchema=[{"AttributeName": "chip_uid", "KeyType": "HASH"}, {"AttributeName": "ts_ms", "KeyType": "RANGE"}],
                            AttributeDefinitions=[{"AttributeName": "chip_uid", "AttributeType": "S"}, {"AttributeName": "ts_ms", "AttributeType": "N"}],
                            BillingMode="PAY_PER_REQUEST")


@mock_aws
def test_valid_payload_is_stored():
    from aws_lambda.handler import lambda_handler
    t = _table()
    r = lambda_handler({"chip_uid": "0x7F3901", "ts_ms": 1789331760000, "accel_g": 5.04, "gyro_dps": 181.2,
                        "temp_delta_c": 0.69, "pressure_pa": 512, "humidity_delta": 24.8})
    assert r["statusCode"] == 200 and t.scan()["Count"] == 1


@mock_aws
def test_invalid_payloads_are_rejected():
    from aws_lambda.handler import lambda_handler
    t = _table()
    assert lambda_handler({"chip_uid": "0x1", "accel_g": 5})["statusCode"] == 400
    assert lambda_handler({"chip_uid": "0x7F3901", "accel_g": 9999, "gyro_dps": 1, "temp_delta_c": 0, "pressure_pa": 0, "humidity_delta": 0})["statusCode"] == 400
    assert t.scan()["Count"] == 0
