# Dubnium.py

**Dubnium** is a lightweight, file-based NoSQL database for Python. It provides JSON/text storage, versioning, snapshots, TTL (time-to-live), gzip compression, indexing, and a built-in REST API server.

It’s designed for experimentation, learning, and small projects where a simple database engine is sufficient. It was based on [coolstone-tech/dubnium](https://github.com/coolstone-tech/dubnium) and was developed as a study project for the CSE 20 Final Exam to practice core course concepts including file I/O, object-oriented programming, inheritance, and exception handling.

## Table of Contents

1. [Installation](#installation)
2. [Creating a Database](#creating-a-database)
3. [Records](#records)

   * [CRUD](#crud)
   * [Versioning & Snapshots](#versioning--snapshots)
   * [TTL / Expiration](#ttl--expiration)
4. [Collections / Sub-databases](#collections--sub-databases)
5. [Schema Validation](#schema-validation)
6. [Indexing & Search](#indexing--search)
7. [Compression](#compression)
8. [REST API Server](#rest-api-server)
9. [Utilities](#utilities)
10. [Backup / Zip](#backup--zip)



## Installation

Install dependencies:

```bash
pip install python-Levenshtein
```

Include `dubnium.py` in your project.



## Creating a Database

```python
from dubnium import Dubnium

# Create a database with JSON extension and versioning enabled
db = Dubnium("mydb", config={"ext":"json", "versioning":True})
```



## Records

### CRUD (Create, Read, Update, Delete)

```python
# Create a record
db.create("user1", '{"name":"Alice","age":25}')

# Read a record
record = db.get("user1")
print(record.read())  # {'name': 'Alice', 'age': 25}

# Update / overwrite a record
record.overwrite('{"name":"Alice","age":26}')

# Append to a record
record.append("user1", "\nAdditional line")

# Delete (soft delete)
record.delete()  # moves to .trash folder

# Restore from trash
db.restore_from_trash("user1")
```



### Versioning & Snapshots

```python
# Save a manual snapshot
record.save_snapshot()

# List all snapshots
print(record.list_snapshots())  # e.g., ['user1-1700000000.json']

# Retrieve data from a snapshot
snapshot_data = record.get_snapshot(1700000000)
```



### TTL / Expiration

```python
# Create a record that expires in 60 seconds
db.create("session1", '{"user":"Alice"}', ttl=60)

# Reading after expiration returns None
print(db.get("session1").read())  # None if expired
```



## Collections / Sub-databases

```python
# Create a collection / sub-database
users = db.collection("users")

# Add records to collection
users.create("user2", '{"name":"Bob","age":30}')
```



## Schema Validation

```python
# Define schema
db.schema({"name": str, "age": int})

# Valid record
db.create("user3", '{"name":"Charlie","age":30}')  # ✅

# Invalid record (missing age)
# db.create("user4", '{"name":"Dave"}')  # ❌ Raises ValueError
```



## Indexing & Search

```python
# Build an index
db.build_index()

# Search by text with fuzzy matching
results = db.search("Alic")  # returns closest matches

# Query using custom function
adult_users = db.query(lambda r: r.get("age", 0) >= 18)
```



## Compression

```python
# Compress all records
db.compress_all()

# Decompress all records
db.decompress_all()

# Compress / write single record
record.write_compressed('{"name":"Alice","age":26}')
```



## REST API Server

```python
# Start REST API
db.serve(host="localhost", port=8000)
```

### Endpoints

| Method | Path            | Description                  |
|  |  | - |
| GET    | /record/<tag>   | Retrieve record data         |
| POST   | /record/<tag>   | Create a record              |
| PUT    | /record/<tag>   | Overwrite record data        |
| DELETE | /record/<tag>   | Permanently delete record    |
| GET    | /search/<query> | Fuzzy search records by text |

**Example using `curl`:**

```bash
# Create a record
curl -X POST http://localhost:8000/record/user1 -d '{"name":"Alice","age":25}'

# Get a record
curl http://localhost:8000/record/user1

# Overwrite
curl -X PUT http://localhost:8000/record/user1 -d '{"name":"Alice","age":26}'

# Delete
curl -X DELETE http://localhost:8000/record/user1

# Search
curl http://localhost:8000/search/Alic
```



## Utilities

```python
# Iterate through records
for rec in db.iter():
    print(rec.tag, rec.read())

# Get database size in bytes
print(db.size())

# Empty trash
db.empty_trash()
```



## Backup / Zip

```python
# Create a zip backup of the database
db.zip()
```



## License

MIT License — free to use and modify.