# Demo hub

One landing page for every demo app.

```bash
.venv/bin/python hub/app.py      # http://localhost:8090   (or: make hub)
```

- Lists Bank of Dan and the seven verticals with a live status (stopped, starting, running, dry run or live).
- **Launch** starts the app as a child process and opens it in the same tab. **Stop** ends it. **Stop all** ends everything the hub started.
- Default is **Dry run** (nothing sent to Arize). **Live to Arize** asks for confirmation, then launches apps without `--dry-run`, so each creates its own Arize project on its first trace.
- Each app shows an "All demos" link (bottom-left) back to the hub.
- Apps started outside the hub (for example Bank of Dan) are shown as running; the hub only stops apps it started.
- Stopping the hub (Ctrl+C) also stops the apps it started. Logs: `/tmp/hub_<id>.log`.

Ports: bank 8000, retail 8001, airline 8002, pharma 8003, healthcare 8004, utilities 8005, telecom 8006, insurance 8007, hub 8090.

## Friendly app URLs

The hub also acts as a small reverse proxy. Each app is reachable by name on the hub's port:

| App | URL |
|---|---|
| Bank of Dan | http://bank.localhost:8090 |
| Fernhill | http://fernhill.localhost:8090 |
| Wren Air | http://wren.localhost:8090 |
| Meridian Therapeutics | http://meridian.localhost:8090 |
| Harborview Health | http://harborview.localhost:8090 |
| Brightgrid Energy | http://brightgrid.localhost:8090 |
| Nimbus Mobile | http://nimbus.localhost:8090 |
| Lantern Insurance | http://lantern.localhost:8090 |

The direct `localhost:<port>` URLs still work. The hub's Open buttons use the names above.
`*.localhost` resolves to your own machine in Chrome, Firefox and Edge. If a browser does not resolve it, use the direct port URL.
