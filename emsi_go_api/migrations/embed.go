package migrations

import "embed"

// Files contains the SQL migrations shipped with the service.
//
//go:embed *.sql
var Files embed.FS
