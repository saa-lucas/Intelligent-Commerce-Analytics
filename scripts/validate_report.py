"""Validate report metadata against Microsoft schemas. No data or credentials sent."""

import json
import re
import urllib.parse
import urllib.request
from pathlib import Path

from jsonschema import Draft7Validator
from referencing import Registry, Resource
from referencing.jsonschema import DRAFT7


def load_schema(url):
    if not url.startswith("https://developer.microsoft.com/json-schemas/fabric/"):
        raise ValueError(url)
    with urllib.request.urlopen(url, timeout=45) as response:
        return json.load(response)


def main():
    files = {
        p: json.loads(p.read_text(encoding="utf8"))
        for p in Path("powerbi").rglob("*")
        if p.suffix in {".pbip", ".pbir", ".pbism", ".json"}
    }
    urls = {d["$schema"] for d in files.values()}
    schemas = {}
    while urls:
        url = urls.pop()
        if url in schemas:
            continue
        d = schemas[url] = load_schema(url)
        for link in re.findall(r'"\$ref": "([^"]+)"', json.dumps(d)):
            urls.add(urllib.parse.urljoin(url, link.split("#")[0]))
    reg = Registry().with_resources(
        (k, Resource.from_contents(v, default_specification=DRAFT7))
        for k, v in schemas.items()
    )
    n = 0
    for path, data in files.items():
        v = Draft7Validator(schemas[data["$schema"]], registry=reg)
        for err in v.iter_errors(data):
            print(path, err.json_path, err.message[:220])
            n += 1
    print(len(files), "files", len(schemas), "schemas", n, "errors")
    if n:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
