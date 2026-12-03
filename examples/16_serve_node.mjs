// Query the local sidecar; Node with built-in fetch, fake teacher, $0, <1s normally.
// Requires examples/14_serve.py's server at 127.0.0.1:8080.
const response = await fetch("http://127.0.0.1:8080/route", {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify({ input: "refund ticket please" }),
  signal: AbortSignal.timeout(5000),
});
const result = await response.json();
if (!response.ok) throw new Error(`Sidecar HTTP ${response.status}: ${JSON.stringify(result)}`);
if (result.answer !== "refund") throw new Error("Unexpected synthetic answer");
console.log(JSON.stringify(result, null, 2));
