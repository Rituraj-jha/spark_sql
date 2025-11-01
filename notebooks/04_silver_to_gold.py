# Databricks notebook source
# MAGIC %run "/Users/riturajjha300502@gmail.com/utils/encryption_util"

# COMMAND ----------

# Read Silver Delta tables
expedia_silver_df = spark.read.format("delta").table("silver.expedia_processed")
hotel_weather_silver_df = spark.read.format("delta").table("silver.hotel_weather_processed")

# Define PII columns
pii_columns_expedia = ["user_id"]
pii_columns_hotel = ["address", "name"]

# Decrypt PII for analysis
expedia_df_dec = decrypt_df_columns(expedia_silver_df, pii_columns_expedia)
hotel_weather_df_dec = decrypt_df_columns(hotel_weather_silver_df, pii_columns_hotel)

# COMMAND ----------

from pyspark.sql.functions import col, abs as abs_col, month, year, to_date, datediff, avg

# Ensure date formats
expedia_df_dec = expedia_df_dec.withColumn("srch_ci", to_date("srch_ci")) \
                               .withColumn("srch_co", to_date("srch_co"))

hotel_weather_df_dec = hotel_weather_df_dec.withColumn("wthr_date", to_date("wthr_date"))

# Join: a hotel is matched if hotel_id matches and wthr_date is between srch_ci and srch_co
joined_df = expedia_df_dec.join(
    hotel_weather_df_dec,
    (expedia_df_dec.hotel_id == hotel_weather_df_dec.id) &
    (hotel_weather_df_dec.wthr_date >= expedia_df_dec.srch_ci) &
    (hotel_weather_df_dec.wthr_date <= expedia_df_dec.srch_co),
    "inner"
)

# COMMAND ----------

from pyspark.sql.functions import col, year, month, max as spark_max, min as spark_min, abs as spark_abs

top10_temp_diff_df = joined_df.groupBy(
    col("hotel_id"),
    year(col("wthr_date")).alias("year"),
    month(col("wthr_date")).alias("month")
).agg(
    spark_abs(spark_max(col("avg_tmpr_c").cast("double")) - spark_min(col("avg_tmpr_c").cast("double"))).alias("abs_temp_diff")
).orderBy(col("abs_temp_diff").desc()).limit(10)

# Save to Gold
top10_temp_diff_df.write.format("delta").mode("overwrite").saveAsTable("gold.top_10_temp_diff_monthly")

# COMMAND ----------

from pyspark.sql.functions import col, year, month, count

# Count visits per hotel per month (based on check-in date month/year)
top10_busiest_df = expedia_df_dec.groupBy(
    col("hotel_id"),
    year(col("srch_ci")).alias("year"),
    month(col("srch_ci")).alias("month")
).agg(
    count("*").alias("visit_count")
).orderBy(col("visit_count").desc()).limit(10)

# Save to Gold
top10_busiest_df.write.format("delta").mode("overwrite").saveAsTable("gold.top_10_busiest_hotels_monthly")

# COMMAND ----------

from pyspark.sql.functions import datediff, first, last, avg

# Filter stays longer than 7 days
extended_stay_df = joined_df.withColumn(
    "stay_duration",
    datediff(col("srch_co"), col("srch_ci"))
).filter(col("stay_duration") > 7)

# Group by hotel and booking range, calculate temp trend & average temp
weather_trend_df = extended_stay_df.groupBy(
    col("hotel_id"),
    col("srch_ci"),
    col("srch_co")
).agg(
    (last(col("avg_tmpr_c").cast("double")) - first(col("avg_tmpr_c").cast("double"))).alias("temp_trend"),
    avg(col("avg_tmpr_c").cast("double")).alias("avg_temp")
)

# Save to Gold
weather_trend_df.write.format("delta").mode("overwrite").saveAsTable("gold.weather_trend_extended_stay")

# COMMAND ----------

print("=== Top 10 Hotels with Max Absolute Temp Difference per Month ===")
spark.sql("SELECT * FROM gold.top_10_temp_diff_monthly").show(truncate=False)

print("\n=== Top 10 Most Visited Hotels per Month ===")
spark.sql("SELECT * FROM gold.top_10_busiest_hotels_monthly").show(truncate=False)

print("\n=== Weather Trend for Extended Stays (> 7 days) ===")
spark.sql("SELECT * FROM gold.weather_trend_extended_stay").show(truncate=False)