# Databricks notebook source
# Create Bronze Schema
spark.sql("CREATE DATABASE IF NOT EXISTS bronze")

# Create Silver Schema
spark.sql("CREATE DATABASE IF NOT EXISTS silver")

# Create Gold Schema
spark.sql("CREATE DATABASE IF NOT EXISTS gold")

# Optional: verify schemas
spark.sql("SHOW DATABASES").show()