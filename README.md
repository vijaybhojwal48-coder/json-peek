# json-peek

A lightweight, zero-dependency Python CLI tool to **validate**, **format**, **query**, and **summarize** JSON files or standard input.

## Features

- **Zero dependencies** — uses only the Python standard library (Python 3.8+)
- **Validate** JSON syntax with clear line/column error reporting
- **Format** JSON with custom indentation, sorted keys, or compact output
- **Query** nested values with simple dot/bracket paths (including negative list indices like `items[-1]`)
- **Summarize** the structure of large JSON documents at a glance

## Installation

Clone the repository and run directly with Python, or install locally in editable mode:

```bash
git clone https://github.com/vijaybhojwal48-coder/json-peek.git
cd json-peek
pip install -e .
```

You can also run it without installing:

```bash
python3 -m json_peek --help
```

## Usage

### Validate JSON

```bash
json-peek validate data.json
echo '{"hello": "world"}' | json-peek validate
```

### Format or Minify

```bash
json-peek format data.json --sort-keys --indent 2
json-peek format data.json --compact
```

### Query by Path

```bash
echo '{"users":[{"name":"Asha"},{"name":"Rohan"}]}' | json-peek get 'users[0].name' --raw
# Asha

echo '{"users":[{"name":"Asha"},{"name":"Rohan"}]}' | json-peek get '$.users[-1]'
# {
#   "name": "Rohan"
# }
```

### Summarize Structure

```bash
echo '{"users":[{"id":1,"name":"Asha"}],"count":1}' | json-peek summary
# root: object[2]
# users: list[1]
# users[0]: object[2]
# users[0].id: int
# users[0].name: str
# count: int
```

## Running Tests

```bash
python3 -m unittest discover -s tests -v
```

## License

[MIT](LICENSE)
