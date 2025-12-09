# Dubnium Cheat Sheet
This is a compact cheat sheet for quick reference. It’s organized by category with short one-liners so you can use the database fast without reading tutorials.

## **Database**

```python
from dubnium import Dubnium

# Create a database
db = Dubnium("mydb", config={"ext":"json", "versioning":True})

# Create a collection / sub-database
users = db.collection("users")

# Set schema for validation
db.schema({"name": str, "age": int})

# Build / delete index
db.build_index()
db.delete_index()

# Get database size
db.size()

# Zip / backup database
db.zip()
```



## **Records**

```python
# Get record object
record = db.get("user1")

# Create record (optional TTL)
db.create("user1", '{"name":"Alice","age":25}', ttl=60)

# Read record
db.get("record").read()

# Overwrite record
db.get("record").overwrite('{"name":"Alice","age":26}')

# Append to record
db.get("record").append("user1", "\nAdditional line")

# Prepend to record
db.get("record").prepend("Start line\n")

# Empty record
db.get("record").empty()

# Delete record (soft / permanent)
db.get("record").delete()           # soft → .trash
db.get("record").delete(permanent=True)

# Delete all from trash
db.empty_trash()

# Restore from trash
db.restore_from_trash("user1")

# Clone record
db.get("record").clone("user1_copy")

# Retag record
db.get("record").retag("new_tag")
```



## **Versioning & Snapshots**

```python
# Save snapshot manually
db.get("record").save_snapshot()

# List snapshots
db.get("record").list_snapshots()   # ["user1-<timestamp>.json"]

# Get snapshot data
db.get("record").get_snapshot(timestamp)

# Delete snapshots
db.get("record").delete_snapshot(timestamp)
db.get("record").delete_all_snapshots()
```



## **TTL / Expiration**

```python
# Create record with TTL
db.create("session1", '{"user":"Alice"}', ttl=60)

# Read automatically checks TTL
db.get("session1").read()  # None if expired
```



## **Compression**

```python
# Compress single record
db.get("record").write_compressed('{"name":"Alice"}')

# Compress all records
db.compress_all()

# Decompress all records
db.decompress_all()
```



## **Indexing & Search**

```python
# Build index
db.build_index()

# Search with fuzzy matching
db.search("Alic")

# Query records with custom function
results = db.query(lambda r: r.get("age",0) > 18)
```



## **Iteration & Utilities**

```python
# Iterate through records
for rec in db.iter():
    print(rec.tag, rec.read())

# Check if record exists
db.exists("user1")
```



## **REST API Server**

```python
# Start server
db.serve(host="localhost", port=8000)
```

### Endpoints

| Method | Path            | Action                    |
| ------ | --------------- | ------------------------- |
| GET    | /record/<tag>   | Read record               |
| POST   | /record/<tag>   | Create record             |
| PUT    | /record/<tag>   | Overwrite record          |
| DELETE | /record/<tag>   | Delete record permanently |
| GET    | /search/<query> | Fuzzy search records      |

**Example using `curl`:**

```bash
curl -X POST http://localhost:8000/record/user1 -d '{"name":"Alice"}'
curl http://localhost:8000/record/user1
curl -X PUT http://localhost:8000/record/user1 -d '{"name":"Alice","age":26}'
curl -X DELETE http://localhost:8000/record/user1
curl http://localhost:8000/search/Alic
```



## **Collections**

```python
# Create / access sub-collection
users = db.collection("users")
users.create("user2", '{"name":"Bob"}')
```