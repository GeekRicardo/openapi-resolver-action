# OpenAPI Resolver for FastMCP

GitHub Action to convert Swagger 2.0 to OpenAPI 3.0 and resolve all `$ref` references for FastMCP compatibility.

## Features

- ✅ Convert Swagger 2.0 to OpenAPI 3.0
- ✅ Recursively resolve all `$ref` references
- ✅ Handle circular references gracefully
- ✅ Support both JSON and YAML input
- ✅ Output statistics (paths count, schemas count)

## Usage

```yaml
- name: Resolve OpenAPI for FastMCP
  uses: YOUR_USERNAME/openapi-resolver-action@v1
  with:
    input-file: 'docs/swagger.json'
    output-file: 'docs/openapi3_resolved.json'
    convert-from-swagger: 'true'
