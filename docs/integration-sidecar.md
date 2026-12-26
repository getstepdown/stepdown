# Call the local sidecar from curl or Node

These recipes use `stepdown serve`: `POST /route` accepts exactly an `input` string
and returns a JSON `RouteResult`, including `answer` and route diagnostics.

From the repository root with Stepdown installed:

```sh
python examples/14_serve.py
PYTHONPATH=examples stepdown serve data/examples/sidecar --fallback-entrypoint _bootstrap:fake_teacher --fallback-timeout 2
```

In another terminal:

```sh
sh examples/15_serve_curl.sh
node examples/16_serve_node.mjs
```

The artifact is generated from original synthetic ticket strings and the fallback
is a local fake function; API spend is $0. Use a new `--out` directory to rebuild
an artifact and pass the same path to `serve`. Stop the server with Ctrl-C.
The server binds to localhost only and limits request bytes. To require a bearer
token, set `STEPDOWN_SERVE_TOKEN` before starting it and send
`Authorization: Bearer <token>`. The CLI uses a 30-second default fallback timeout; this recipe
explicitly sets two seconds. For a container or load-balancer probe, use
`curl http://127.0.0.1:8080/health`. Timed-out synchronous callables may continue running.
No online provider is attached, and this example makes no throughput claim.
