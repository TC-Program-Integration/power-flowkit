# parallel-branches

parallel(ok("Start"), {...}) starts branches together; the last action names every branch in its unAfter (ok("Branch_A", "Branch_B")) to wait for all of them.

```bash
flowkit check examples/parallel-branches
```

