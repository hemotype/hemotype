# files

Multipart uploads, downloads, a static folder, a single-page app with fallback and a template page, in one API.

- **Upload** (`POST /files`, `POST /files/batch`): `multipart/form-data` bodies. The ops take the raw body and are registered with `Spec.form_with`, so the App parses and validates the form (title length, file required, 1..5 files) before the handler and `/docs` shows the file fields as binary. Files are written with `hemotype.Upload.spool` as `<random>-<safe name>` inside the uploads folder; a client name like `../../x` is reduced to `x` and never leaves the folder. A part over 5 MiB answers 413.
- **Download** (`GET /files/{id}`): `hemotype.file`, with `Content-Disposition: attachment`, `ETag`/304 and `Range`.
- **Static folder** (`hemotype.Static`, `/static/...`): traversal, dotfiles and symlinks answer 404.
- **Single-page app** (`hemotype.Frontend`, `/app/...`): real files first; a browser route such as `/app/settings` gets `web/index.html`; `/app/missing.js` stays 404; API routes always win.
- **Template page** (`GET /gallery`): `hemotype.Templates.load` + `hemotype.page`; values are HTML-escaped.

`/docs`, `/reference` and `/openapi.json` come from `hemotype.App`; this example has no docs code.

## Run

```sh
cd examples/files && blood run                     # http://127.0.0.1:8000 (HEMOTYPE_PORT / HEMOTYPE_HOST change it)
FILES_ROOT=examples/files blood run examples/files  # from the repository root
blood test examples/files                           # from the repository root
```

`FILES_ROOT` (default `.`) holds `static/`, `web/` and `templates/`; `FILES_UPLOADS` (default `$FILES_ROOT/uploads`, created at startup, git-ignored) receives the uploaded files.

```sh
curl -F title=Hello -F file=@notes.txt localhost:8000/files
curl -OJ localhost:8000/files/1
open http://127.0.0.1:8000/gallery
```

## Limits

Quota: `FilesConfig.max_files` (default 100) and `max_bytes` (default 50 MiB, total) cap what the example keeps; beyond them an upload answers 507 and nothing is written. Downloads use sequential ids (`/files/1`, `/files/2`, ..) and need no credentials: anyone can enumerate and read every stored file. That is acceptable for an example only; put `hemotype.SecureApp` and unguessable ids in front of a real file store.

The file list lives in memory (the bytes stay on disk, the list is lost on restart). Uploads are held in memory while parsed (`hemotype.multipart` has no streaming); no virus scan, no quota.
