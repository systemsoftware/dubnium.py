import json
import os
import shutil
import Levenshtein
import gzip
import time
import http.server

def is_gzip(path):
    try:
        with open(path, "rb") as f:
            magic = f.read(2)
            return magic == b"\x1f\x8b"
    except FileNotFoundError:
        return False
    
class DubniumServerHandler(http.server.SimpleHTTPRequestHandler):
    db = None
    def _send_json(self, obj, status=200):
        data = json.dumps(obj).encode('utf-8')
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)
    def _not_found(self):
        self.send_response(404)
        self.end_headers()
    def do_GET(self):
        if self.path.startswith("/record/"):
            tag = self.path[len("/record/"):]
            record = self.db.get(tag)
            if record:
                self.send_response(200)
                self._send_json({"tag": tag, "data": record.read()})
            else:
                self._not_found()
        elif(self.path.startswith("/search/")):
            query = self.path[len("/search/"):]
            results = self.db.search(query)
            self.send_response(200)
            self._send_json({"query": query, "results": results})
        else:
            self._not_found()
    def do_POST(self):
        tag = self.path[len("/record/"):]
        length = int(self.headers['Content-Length'])
        data = self.rfile.read(length).decode('utf-8')
        self.db.create(tag, data)
    def do_DELETE(self):
        tag = self.path[len("/record/"):]
        record = self.db.get(tag)
        if record:
            record.delete(permanent=True)
            self.send_response(200)
            self.end_headers()
        else:
            self._not_found()
    def do_PUT(self):
        tag = self.path[len("/record/"):]
        length = int(self.headers['Content-Length'])
        data = self.rfile.read(length).decode('utf-8')
        record = self.db.get(tag)
        if record:
            record.overwrite(data)
            self.send_response(200)
            self.end_headers()
        else:
            self._not_found()

class Record:
    tag = ""
    dir = ""
    ext = "json"
    versioning = False
    def __init__(self, tag, dir, ext, versioning=False):
        self.tag = tag
        self.dir = dir
        self.ext = ext
        self.versioning = versioning
        os.makedirs(self.dir, exist_ok=True)
    def locate(self, tag=None):
        return f"{self.dir}/{tag if tag is not None else self.tag}.{self.ext}"
    def locate_snapshot(self, time, tag=None):
        os.makedirs(f"{self.dir}/.snapshots", exist_ok=True)
        return f"{self.dir}/.snapshots/{f'{tag}-{time}' if tag is not None else f'{self.tag}-{time}'}.{self.ext}"
    def read(self):
        try:
            with open(self.locate(), "r") as f:
                if is_gzip(self.locate()):
                    with gzip.open(self.locate(), 'rt') as gf:
                        if(self.ext == "json"):
                            return json.load(gf)
                        else:
                            return gf.read()
                elif(self.ext == "json"):
                    j = json.load(f)
                    if("_expires" in j):
                        if(time.time() > j["_expires"]):
                            self.delete(permanent=True)
                            return None
                    return j
                else:
                    return f.read()
        except FileNotFoundError:
            print(f"Record {self.tag} not found in {self.dir}")
            return None
    def save_snapshot(self):
        with open(self.locate(), "r") as f:
            with open(self.locate_snapshot(time.time()), "w") as snapshot:
                snapshot.write(f.read())
        return self
    def append(self, tag, data):
        with open(self.locate(), "a") as f:
            if(self.versioning): self.save_snapshot()
            f.write(data)
        return self
    def delete(self, permanent=False):
        if(self.versioning): self.save_snapshot()
        if(permanent):
            os.remove(self.locate())
        else:
            os.makedirs(f"{self.dir}/.trash", exist_ok=True)
            shutil.move(self.locate(), f"{self.dir}/.trash/{self.tag}.{self.ext}")
        return self
    def overwrite(self, data):
        if(self.versioning): self.save_snapshot()
        with open(self.locate(), "w") as f:
            f.write(data)
        return self
    def syncWith(self, other):
        with open(self.locate(), "w") as f1:
            with open(other.locate(), "r") as f2:
                if(self.versioning): self.save_snapshot()
                f1.write(f2.read())
        return self
    def clone(self, clone_tag):
        with open(self.locate(clone_tag), "w") as clone:
            with open(self.locate(), "r") as f:
                clone.write(f.read())
        return Record(clone_tag, self.dir, self.ext, self.versioning)
    def retag(self, new_tag):
        new_record = Record(new_tag, self.dir, self.ext, self.versioning)
        os.rename(self.locate(), new_record.locate())
        return new_record
    def empty(self):
        with open(self.locate(), "w") as f:
            if(self.versioning): self.save_snapshot()
            f.write("")
        return self
    def to_json(self):
            return json.load(self.read())
    def truncate(self, len):
        with open(self.locate(), "w") as f:
            f.truncate(len)
    def prepend(self, content):
        with open(self.locate(), "r+") as f:
            old_content = f.read()
            f.seek(0, 0)
            if(self.versioning): self.save_snapshot()
            f.write(content + old_content)
    def symlink(self, target):
        os.symlink(self.locate(), target)
        return self
    def copy_out(self, target):
        shutil.copy(self.locate(), target)
        return self
    def __str__(self):
        return str(self.read())
    def __lt__(self, other):
        return self.tag < other.tag
    def __eq__(self, other):
        return self.tag == other.tag
    def __hash__(self):
        return hash(self.tag)
    def write_compressed(self, data):
        with gzip.open(self.locate(), 'wt') as f:
            f.write(data)
        return self
    def delete_snapshot(self, timestamp):
        os.remove(self.locate_snapshot(timestamp))
        return self
    def delete_all_snapshots(self):
        for file in os.listdir(f"{self.dir}/.snapshots"):
            if os.fsdecode(file).startswith(f"{self.tag}-"):
                os.remove(f"{self.dir}/.snapshots/{os.fsdecode(file)}")
        return self
    def list_snapshots(self, type="t"):
        snapshots = []
        for file in os.listdir(f"{self.dir}/.snapshots"):
            if os.fsdecode(file).startswith(f"{self.tag}-"):
                if(type == "d"):
                    with open(f"{self.dir}/.snapshots/{os.fsdecode(file)}", "r") as f:
                        snapshots.append(f.read())
                elif(type == "i"):
                    snapshots.append(int(os.fsdecode(file).replace(f"{self.tag}-","").replace(f".{self.ext}","")))
                else:
                    snapshots.append(os.fsdecode(file))
        return snapshots
    def get_snapshot(self, timestamp):
        try:
            with open(self.locate_snapshot(timestamp), "r") as f:
                if(self.ext == "json"):
                    return json.load(f)
                else:
                    return f.read()
        except FileNotFoundError:
            print(f"Snapshot {self.tag}-{timestamp} not found in {self.dir}/.snapshots")
            return None
    
class Dubnium:
    dir = ""
    ext = ""
    name = ""
    versioning = False
    _schema = {}
    def __init__(self, dir, config={ "ext":"", "name":"", "versioning":False }):
        self.dir = dir
        self.ext = config.get("ext", "json")
        self.name = config.get("name", os.path.basename(dir))
        self.versioning = config.get("versioning", False)
        os.makedirs(self.dir, exist_ok=True)
    def locate(self, tag):
        return f"{self.dir}/{tag}.{self.ext}"
    def get(self, tag):
        return Record(tag, self.dir, self.ext, self.versioning)
    def create(self, tag, data="", ttl=None):
        if self._schema is not None and self.ext == "json":
            try:
                obj = json.loads(data)
                for key in self._schema.keys():
                    if key not in obj:
                        raise ValueError(f"Missing key '{key}' in data according to schema")
                    if type(obj[key]) != self._schema[key]:
                        raise ValueError(f"Key '{key}' is not of type {self._schema[key].__name__}")
                for key in obj.keys():
                    if key not in self._schema:
                        raise ValueError(f"Extra key '{key}' in data not defined in schema")
                    if not isinstance(obj[key], self._schema[key]):
                        raise ValueError(f"Key '{key}' is not of type {self._schema[key].__name__}")
            except json.JSONDecodeError as e:
                raise ValueError(f"Data is not valid JSON: {e}")
        with open(self.locate(tag), "w") as f:
            if ttl is not None and self.ext == "json":
                obj = json.loads(data)
                obj["_expires"] = time.time() + ttl
                data = json.dumps(obj)
            f.write(data)
        return Record(tag, self.dir, self.ext, self.versioning)
    def set_tag(self, old, new):
        old_ = Record(old, self.dir, self.ext, self.versioning)
        new_ = Record(new, self.dir, self.ext, self.versioning)
        os.rename(old_.locate(), new_.locate())
        return new_
    def close(self):
       shutil.rmtree(self.dir)
    def get_all(self, type, from_index=False, limit=None):
        data = []
        count = 0
        iter = []
        if(from_index):
            with open(f"{self.dir}/.index.json", "r") as f:
                index = json.load(f)
                for k in index.keys():
                    iter.append(k)
        else:
            iter = [file for file in os.listdir(self.dir) if os.fsdecode(file).endswith(f".{self.ext}")]
        for file in iter:
            n = os.fsdecode(file).replace(".json","")
            if(type == "r"):
                data.append(Record(n, self.dir, self.ext, self.versioning))
            elif(type == "dt"):
                try:
                    with open(self.locate(n), "r") as f:
                        data.append({
                            "tag":n,
                            "data":f.read()
                        })
                except:
                    print(self.locate(n), "not found")
                    pass
            elif(type == "d"):
                try:
                    with open(self.locate(n), "r") as f:
                        data.append(f.read())
                except:
                    print(self.locate(n), "not found")
                    pass
            else:
                data.append(n)
            count += 1
            if limit is not None and count >= limit:
                break
        return data
    def exists(self, tag):
        return os.path.isfile(self.locate(tag))
    def search(self, query, limit=None):
       return sorted(self.get_all("d", limit=limit), key=lambda x: Levenshtein.distance(x.lower(), query.lower()))
    def get_from_value(self, query, _type="d"):
        r = self.get_all("d")
        if(_type == "t"):
            return self.get_all("t")[r.index(query)]
        else:
            return r[r.index(query)]
    def mkdir(self):
        os.makedirs(self.dir, exist_ok=True)
    def iter(self):
        for file in os.listdir(self.dir):
            yield Record(os.fsdecode(file).replace(f".{self.ext}", ""), self.dir, self.ext, self.versioning)
    def __str__(self):
        return f"Dubnium({self.name}) in {self.dir} with ext {self.ext}"
    def __repr__(self):
        return self.__str__()
    def __eq__(self, other):
        return self.dir == other.dir and self.ext == other.ext and self.name == other.name
    def __hash__(self):
        return hash((self.dir, self.ext, self.name))
    def build_index(self):
        index = {}
        for record in self.get_all("r"):
            index[record.tag] = record.read()
        with open(f"{self.dir}/.index.json", "w") as f:
            json.dump(index, f)
        return self
    def delete_index(self):
        os.remove(f"{self.dir}/.index.json")
        return self
    def empty_trash(self):
        shutil.rmtree(f"{self.dir}/.trash")
        os.makedirs(f"{self.dir}/.trash", exist_ok=True)
        return self
    def restore_from_trash(self, tag):
        shutil.move(f"{self.dir}/.trash/{tag}.{self.ext}", self.locate(tag))
        return self
    def collection(self, name):
        return Dubnium(f"{self.dir}/{name}", {"ext":self.ext, "name":name, "versioning":self.versioning})
    def serve(self, host="localhost", port=8000):
        handler = DubniumServerHandler
        handler.db = self
        server = http.server.HTTPServer((host, port), handler)
        print(f"Serving Dubnium database '{self.name}' at http://{host}:{port}")
        server.serve_forever()
    def schema(self, schema_dict=None):
        if schema_dict is not None:
            self._schema = schema_dict
        return self
    def query(self, func):
        results = []
        for record in self.get_all("r"):
            data = record.read()
            if func(data):
                results.append(record)
        return results
    def size(self):
        _size = 0
        for record in self.get_all("r"):
           _size += os.path.getsize(record.locate())
        return _size
    def compress_all(self):
        for record in self.get_all("r"):
            data = record.read()
            record.write_compressed(data)
        return self
    def decompress_all(self):
        for record in self.get_all("r"):
            if is_gzip(record.locate()):
                with gzip.open(record.locate(), 'rt') as f:
                    data = f.read()
                record.overwrite(data)
        return self
    def zip(self):
        shutil.make_archive(self.dir, 'zip', self.dir)