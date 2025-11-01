# Databricks notebook source
# MAGIC %run "/Users/riturajjha300502@gmail.com/utils/encryption_util"

# COMMAND ----------

# Read Bronze Delta tables
expedia_bronze_df = spark.read.format("delta").table("bronze.expedia_raw")
hotel_weather_bronze_df = spark.read.format("delta").table("bronze.hotel_weather_raw")

# COMMAND ----------

pii_columns_expedia = ["user_id"]
pii_columns_hotel = ["address", "name"]

# Decrypt the encrypted Bronze PII fields
expedia_df_dec = decrypt_df_columns(expedia_bronze_df, pii_columns_expedia)
hotel_weather_df_dec = decrypt_df_columns(hotel_weather_bronze_df, pii_columns_hotel)

# COMMAND ----------

from pyspark.sql.functions import trim, col, to_timestamp, when
from pyspark.sql.types import IntegerType

# --- Trim whitespace on all string fields ---
for field_name, dtype in expedia_df_dec.dtypes:
    if dtype == "string":
        expedia_df_dec = expedia_df_dec.withColumn(field_name, trim(col(field_name)))

for field_name, dtype in hotel_weather_df_dec.dtypes:
    if dtype == "string":
        hotel_weather_df_dec = hotel_weather_df_dec.withColumn(field_name, trim(col(field_name)))

# --- Standardize date formats ---
expedia_df_dec = expedia_df_dec.withColumn("srch_ci", to_timestamp(col("srch_ci"))) \
                               .withColumn("srch_co", to_timestamp(col("srch_co")))

hotel_weather_df_dec = hotel_weather_df_dec.withColumn("wthr_date", to_timestamp(col("wthr_date")))

# --- Cast data types if necessary ---
# Example: ensure site_name is integer
expedia_df_dec = expedia_df_dec.withColumn("site_name", col("site_name").cast(IntegerType()))

# --- Replace blanks with NULL ---
for field_name, dtype in expedia_df_dec.dtypes:
    if dtype == "string":
        expedia_df_dec = expedia_df_dec.withColumn(field_name, when(col(field_name) == "", None).otherwise(col(field_name)))

for field_name, dtype in hotel_weather_df_dec.dtypes:
    if dtype == "string":
        hotel_weather_df_dec = hotel_weather_df_dec.withColumn(field_name, when(col(field_name) == "", None).otherwise(col(field_name)))

# --- Rename columns if needed (example below, optional) ---
# expedia_df_dec = expedia_df_dec.withColumnRenamed("date_time", "booking_datetime")

# --- Remove records with NULLs in critical fields ---
expedia_df_dec = expedia_df_dec.dropna(subset=["hotel_id", "srch_ci", "srch_co"])
hotel_weather_df_dec = hotel_weather_df_dec.dropna(subset=["id", "wthr_date"])

# --- Remove duplicate rows ---
expedia_df_dec = expedia_df_dec.distinct()
hotel_weather_df_dec = hotel_weather_df_dec.distinct()

# COMMAND ----------

expedia_df_enc = encrypt_df_columns(expedia_df_dec, pii_columns_expedia)
hotel_weather_df_enc = encrypt_df_columns(hotel_weather_df_dec, pii_columns_hotel)

# COMMAND ----------

expedia_df_enc.write.format("delta").mode("overwrite").saveAsTable("silver.expedia_processed")
hotel_weather_df_enc.write.format("delta").mode("overwrite").saveAsTable("silver.hotel_weather_processed")

# COMMAND ----------

spark.sql("SELECT * FROM silver.expedia_processed LIMIT 5").show(truncate=False)
spark.sql("SELECT * FROM silver.hotel_weather_processed LIMIT 5").show(truncate=False)