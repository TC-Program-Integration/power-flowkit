# secure-http

The token is an environment variable (EnvironmentVariable), so it is never written into the flow, and secureData hides the call's inputs and outputs in run history. lowkit check flags literal secrets in Http headers, queries and URIs.

```bash
flowkit check examples/secure-http
```

