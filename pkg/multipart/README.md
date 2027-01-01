# hemotype.multipart

Pure package (`caps: []`, depends on `std` only) that parses `multipart/form-data` and
`application/x-www-form-urlencoded` bodies with limits. Built for untrusted input: failures are typed
`FormError`s, all lengths are checked and slicing stays inside the body.

- `Limits { max_fields, max_files, max_part_bytes, max_total_bytes, max_part_headers }`, `Limits.default()` (1000, 100, 10 MiB, 50 MiB, 16), setters `with_max_fields/with_max_files/with_max_part_bytes/with_max_total_bytes/with_max_part_headers(l, n) -> Limits`.
- `Field { name, value }`, `FilePart { field, filename, content_type, headers, data }`, `Form { fields, files }`.
- `FilePart.safe_filename(f) -> str`: basename only, no separators/control chars, max 255 bytes, never `.`/`..` (`unnamed` instead). `FilePart.filename` is the raw client value: never use it as a path.
- `Form.value(f, name) -> Option<str>` first value; `Form.values(f, name) -> Vec<str>`; `Form.file(f, name) -> Option<FilePart>`; `Form.files_named(f, name) -> Vec<FilePart>`; `Form.has(f, name) -> bool`; `Form.checkbox(f, name) -> bool` (`on/true/1/yes`, any case); `Form.names(f) -> Vec<str>` (distinct, fields then files).
- `FormError { NoBoundary, Malformed, TooManyFields, TooManyFiles, PartTooLarge, BodyTooLarge, TooManyHeaders, BadEncoding }`, each with `detail: str`; `FormError.status(e) -> u16` (413 for size/count limits, 400 otherwise); `FormError.message(e) -> str`.
- `boundary(content_type: str) -> Option<str>`: quoted or bare `boundary=` parameter, name is case-insensitive.
- `parse_multipart(content_type: str, body: [u8], limits: Limits) -> Form fails { FormError }`.
- `parse_urlencoded(body: str, limits: Limits) -> Form fails { FormError }`.
- `encode_multipart(boundary: str, fields: Vec<Field>, files: Vec<FilePart>) -> Vec<u8>`: CRLF body for tests and clients.

## Behaviour and limits
- CRLF and bare LF accepted; preamble and epilogue ignored; a part with `filename` is a file even when empty (default type `application/octet-stream`).
- `filename*=UTF-8''...` wins over `filename`; other charsets are ignored. Quoted strings honour `\"` and `\\`.
- A field value must be valid UTF-8 (`BadEncoding`); header text is decoded lossily.
- The whole body is in memory (no streaming, no spooling to disk): `max_total_bytes` bounds it.
- Nested `multipart/mixed` parts are returned as plain file/field data, not expanded.
- `encode_multipart` does not check that the boundary is absent from the data; a body part that contains `\n--<boundary>` followed by a delimiter-ending byte (CR, LF, space, tab, `--`, end of input) ends the part.
- `TooManyHeaders` answers 413 (it is a size limit); it can be remapped by the caller.
