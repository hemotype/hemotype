# hemotype.schema

Pure package (`caps: []`): JSON Schema model, parser, validator, OpenAPI 3.1 model and renderer, TypeScript renderer. Depends only on `std` and `regex`.


## Model and setters (`schema.blood`)

Setters take the schema by `move` and return it (`Schema.string().min_len(1).max_len(280)`); text arguments are
borrowed and cloned; nested schemas and vectors are passed with `move`. Numbers in constraints are raw JSON text.

- `Schema.new(kind)`, `.any()`, `.string()`, `.integer()`, `.number()`, `.boolean()`, `.object()`, `.array(item)`, `.reference(name)`
- `nullable()`, `describe(text)`, `titled(text)`, `formatted(fmt)`, `deprecate()`, `read_only()`, `write_only()`
- `prop(name, schema)`, `optional_prop(name, schema)`, `forbid_extra()`, `values(additional)` (map)
- `min_len(n)`, `max_len(n)`, `matching(pattern)`, `ge/gt/le/lt/multiple_of(num_text)`
- `min_items(n)`, `max_items(n)`, `unique()`, `enumerate(json_values)`, `default_value(json)`, `example(json)`
- `extension(name, json)`, `any_of(Vec<Schema>)`, `one_of(Vec<Schema>)`

## Registry (`registry.blood`)

- `Registry.new() -> Registry`; `add(mut r, name, move schema) fails { SchemaConflict }` (same schema again is a no-op)
- `get(r, name) -> Option<Schema>`; `names(r) -> Vec<str>` (insertion order); `SchemaConflict { name }`

## Parser (`parse.blood`)

- `Schema.parse(text: str) -> Schema fails { std.json.Bad, SchemaUnsupported }`; `SchemaUnsupported { keyword }`
- Reads the 2020-12 keywords of JSON Schema that OpenAPI 3.1 uses; unknown keywords are ignored; no `type` means `Kind.Any`;
  `$ref` must be `#/components/schemas/<Name>`; `type: [T, "null"]` sets `nullable`.
- Limits: `prefixItems`, `patternProperties`, `not`, `allOf`, `if/then/else`, `$defs` are ignored; a type array with
  several non-null types becomes `Kind.Any`.

## Formats (`formats.blood`)

- `check_format(format, value) -> bool`: `email uuid uri url date date-time time duration ipv4 byte decimal`; unknown formats pass.

## Validator (`validate.blood`, `errors.blood`)

- `validate_json(s, reg, root, body: [u8]) -> Vec<FieldError>`: all errors; malformed JSON gives one `json` error.
  Object members are reported in document order, then missing required properties in schema order. Array
  size rules (`min_items`, `max_items`, `unique`) come before item errors. A value failing `type` is not descended into.
  `input_json` is set for scalar values only. Integers accept whole numbers (`3`, `3.0`, `1e2`). Number
  comparison is exact for integers of any size, f64 otherwise. String length counts Unicode scalar values.
- `validate_param(s, reg, location, name, values: Vec<str>) -> Vec<FieldError>`: coerces text (integer, number,
  boolean, string, arrays of those), then runs the same checks. Empty `values` gives `[]`. Non-array schemas read the
  first value. `Any` schemas read values as strings; object and null kinds are rejected as parameters.
- `missing(location, name) -> FieldError`; `field_path(loc) -> str`; `FieldError.to_json(e) -> str`;
  `problem_json(errors) -> str` (the 422 `urn:hemotype:validation` body).
- `json_depth_ok(body: [u8], max: u64) -> bool`: bracket-depth scan outside strings (`json_depth.blood`); `validate_json` rejects depth > 64 with one `json` error "nesting too deep". Reuse it before parsing any untrusted JSON.
- Guards: `$ref` chains longer than 64 hops give a `type` error; `Registry.add` fails `SchemaConflict` for a pure `$ref` cycle; at most 100 errors are collected, then one `truncated` error; each `pattern` is compiled once per call.
- `uniqueItems` sorts scalar keys (numbers by value); array/object items are compared pairwise (quadratic, stops at the first duplicate). `enum`/`const` compare objects ignoring key order and numbers by value; `enum: []` accepts nothing (parse keeps a `x-enum-empty` extension). `required` names without a property get an implicit `any` property. Number texts that overflow f64 (`1e999`) act as +/-infinity.
- Limits: `loc` parts that are all digits print as JSON numbers
  and as `[n]` in `field`, so an object key such as `"1"` is indistinguishable from an array index.


## Rendering: `json.blood`, `render.blood`, `openapi.blood`, `openapi_render.blood`, `typescript.blood`

### JSON helpers
- `quote(s: str) -> str`: JSON string literal (escapes, UTF-8 kept).
- `JsonObject.new()`, `put_raw(mut o, key, raw_json)`, `put_str`, `put_bool`, `put_u64`, `finish(o) -> str`: compact object builder, insertion order kept.
- `json_array(raw_items: Vec<str>) -> str`: JSON array of encoded items.

### Schema JSON
- `Schema.to_json(s: Schema) -> str`: JSON Schema 2020-12 text with a fixed key order; `ref_name` renders `$ref` (+ `description`); `nullable` renders `"type":[T,"null"]`.

### OpenAPI 3.1
- Plain model structs with `pub` fields and `X.new(..)` constructors: `OpenApi`, `Info`, `Contact`, `License`, `Server`, `Tag`, `Operation`, `Parameter` (`ParamIn`), `RequestBody`, `Media`, `ResponseDoc`, `HeaderDoc`, `Example`, `SecurityScheme`, `OAuthFlow`, `SecurityRequirement`, `Callback`. Empty strings mean "absent".
- `OpenApi.to_json(doc) -> str`, `OpenApi.to_json_pretty(doc) -> str`: operations sharing a path share a path item (first-seen order); webhooks keyed by `path`; empty sections omitted; `paths: {}` is emitted when the document has nothing else.
- `OpenApi.find(doc, method, path)`, `find_op(doc, operation_id)`, `schema(doc, name)` -> `Option`.

### TypeScript
- `ts_type(s: Schema) -> str`, `ts_name(text) -> str` (PascalCase), `ts_ident(text) -> str` (camelCase).
- `ts_interfaces(doc) -> str`: `export interface` / `export type` per component.
- `ts_signature(op) -> str`: e.g. `getNote(input: { id: number }): Promise<Note>`.
- `ts_client_files(doc) -> Vec<(str, str)>`: `types.ts`, `client.ts` (`ApiClient`, `ProblemError`), `ops/<name>.ts`, `index.ts`.

### Limits
- Cookie parameters are not part of generated TypeScript inputs. Only the first request-body media type (JSON preferred) is used.
- Operation/ident names are ASCII-only (other characters split words); two operations with the same name overwrite each other's file.
- Constraint numbers and `enum`/`const`/`default`/`examples` are raw JSON text and are not validated by the renderer.
- Callback operations are rendered under their callback expression regardless of `Operation.path`.
