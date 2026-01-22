# Databricks notebook source
# 02_load_bronze_data
# Load raw Expedia & Hotel Weather data into Bronze Delta tables (Batch)

import os
from pyspark.sql.types import (
    StructType, StructField, StringType, DoubleType, IntegerType
)

# ---------------------------------------------------------------------
# 1. Secure Azure Storage configuration (NO HARDCODED SECRETS)
# ---------------------------------------------------------------------

storage_account = "stdevwesteuropetvy3"
storage_account_key = os.getenv("AZURE_STORAGE_KEY")

if not storage_account_key:
    raise Exception("AZURE_STORAGE_KEY environment variable is not set")

spark.conf.set(
    f"fs.azure.account.key.{storage_account}.blob.core.windows.net",
    storage_account_key
)

container_name = "data"

# ---------------------------------------------------------------------
# 2. Define schemas
# ---------------------------------------------------------------------

expedia_schema = StructType([
    StructField("id", IntegerType(), True),
    StructField("user_id", IntegerType(), True),
    StructField("hotel_id", IntegerType(), True),
    StructField("srch_ci", StringType(), True),
    StructField("srch_co", StringType(), True)
])

hotel_weather_schema = StructType([
    StructField("address", StringType(), True),
    StructField("avg_tmpr_c", DoubleType(), True),
    StructField("avg_tmpr_f", DoubleType(), True),
    StructField("city", StringType(), True),
    StructField("country", StringType(), True),
    StructField("geoHash", StringType(), True),
    StructField("id", StringType(), True),
    StructField("latitude", DoubleType(), True),
    StructField("longitude", DoubleType(), True),
    StructField("name", StringType(), True),
    StructField("wthr_date", StringType(), True)
])

# ---------------------------------------------------------------------
# 3. Read raw data (Batch)
# ---------------------------------------------------------------------

expedia_raw_df = spark.read.format("avro").schema(expedia_schema).load(
    f"wasbs://{container_name}@{storage_account}.blob.core.windows.net/m07sparksql/expedia/"
)

hotel_weather_raw_df = spark.read.format("parquet").schema(hotel_weather_schema).load(
    f"wasbs://{container_name}@{storage_account}.blob.core.windows.net/m07sparksql/hotel-weather/"
)

# ---------------------------------------------------------------------
# 4. Encrypt PII columns (using your helper)
# ---------------------------------------------------------------------

AES_KEY_HEX = os.getenv("AES_KEY_HEX")
if not AES_KEY_HEX:
    raise Exception("AES_KEY_HEX environment variable is not set")

from utils.encryption_util import encrypt_df_columns

expedia_pii_cols = ["user_id"]
hotel_weather_pii_cols = ["address", "name"]

expedia_bronze_df = encrypt_df_columns(expedia_raw_df, expedia_pii_cols)
hotel_weather_bronze_df = encrypt_df_columns(hotel_weather_raw_df, hotel_weather_pii_cols)

# ---------------------------------------------------------------------
# 5. Write to Bronze Delta tables
# ---------------------------------------------------------------------

expedia_bronze_df.write.format("delta") \
    .mode("overwrite") \
    .saveAsTable("bronze.expedia_raw")

hotel_weather_bronze_df.write.format("delta") \
    .mode("overwrite") \
    .saveAsTable("bronze.hotel_weather_raw")

# ---------------------------------------------------------------------
# 6. Validation
# ---------------------------------------------------------------------

spark.sql("SELECT * FROM bronze.expedia_raw LIMIT 5").show(truncate=False)
spark.sql("SELECT * FROM bronze.hotel_weather_raw LIMIT 5").show(truncate=False)
