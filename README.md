# Open-PC One

A headless, always-on appliance that runs an AI agent 24/7 with **no monitor
attached**. This repository is the runtime it ships: the RPC-to-WebSocket
bridge, BLE provisioning, the status LED, and the Linux image configuration.

## Prerequisites

- **Docker** (recommended, nothing else needed), or
- **Python 3.11+** and **make** for the native path.
- The tests need **no Bluetooth, no WiFi, no root and no appliance hardware**.
  Provisioning uses a simulated transport and the LED uses a mock driver.

## Run it

```bash
git clone https://github.com/hamishfromatech/open-pc-one.git
cd open-pc-one

make docker-test   # full suite inside the dev container
make docker-run    # engine :8095 (fake child) + MJPEG stand-in :8090
```

Or natively:

```bash
make venv
make test
make run-fake      # WSS bridge on wss://127.0.0.1:8095
```

`make run-fake` starts one supervised fake engine child. It prints the TLS
certificate pin at start-up; the certificate is self-signed, so pin the SHA-256
rather than trusting a public CA. `make docker-run` additionally serves a
generated MJPEG stream on `http://localhost:8090` (`/healthz`, `/v1/mjpeg`) as a
stand-in for the real desktop.

### See the desktop

The appliance has no monitor, so the quickest way to look at what the agent sees
is the dev desktop container: the same `os/scripts/openpc-session` (Xvfb :0 +
XFCE + Chromium) built from the same Debian trixie packages as the image, with
`x11vnc` and noVNC in front of it.

```bash
make docker-desktop     # then open http://localhost:6081/vnc.html
```

Two things exist only in that container: the VNC/noVNC layer (the appliance has
none, because it has no display to look at) and a `--no-sandbox` Chromium wrapper
(the setuid sandbox cannot be used by a non-root user in a container). Chromium's
DevTools stay on `127.0.0.1:9222` inside the container:

```bash
docker compose -f docker-compose.dev.yml exec desktop curl -s localhost:9222/json/list
```

### Prove the edge actually serves

`dev/live_smoke.py` drives a *running* bridge over the real wire - TLS pin,
host_challenge, a one-time pairing code, Ed25519 reauth, subscribe/replay and a
full prompt turn - and prints one PASS/FAIL line per check:

```bash
CODE=$(docker compose -f docker-compose.dev.yml exec -T engine   python -m openpc_engine --state-dir /state pair-code   | python -c 'import json,sys;print(json.load(sys.stdin)["code"])')
docker cp dev/live_smoke.py open-pc-one-dev-engine-1:/tmp/
docker compose -f docker-compose.dev.yml exec -T engine python /tmp/live_smoke.py "$CODE"
```

### What to expect on `wss://localhost:8095`

The socket speaks the frame protocol in
[`contract/engine.asyncapi.yaml`](contract/engine.asyncapi.yaml):

1. Server sends `host_challenge` with a single-use nonce.
2. Client replies with `auth` (an Ed25519 signature over the nonce) and then
   `subscribe {sessionId}`.
3. Server replays `host_hello {state, messages, boundary}`, then live frames:
   `agent_start`, `message_update`, `message_end`, `agent_end`.
4. `prompt {id, message}` starts a turn; `success: true` on the response means
   **accepted**, not finished. Completion arrives as `agent_end`.

To mint a pairing code for a client:

```bash
PYTHONPATH=services/engine/src ./.venv/bin/python -m openpc_engine \
  --state-dir ./.devstate pair-code
```

## Ports

| Port | Service |
|---|---|
| 8095 | `openpc-engine` - WSS bridge to the agent |
| 8090 | Open-PC agent server - MJPEG stream and REST |
| socket | `cua-driver` - `/run/openpc/cua-driver.sock` (no TCP port) |
| 8096 | speech service - ASR/TTS, loopback only |

## Layout

```
services/engine/         openpc-engine  - RPC <-> WSS bridge, fan-out, replay, auth
services/provisioning/   openpc-provision - BLE GATT -> NetworkManager -> mDNS
services/led/            openpc-led     - deterministic status patterns, one service
services/speech/         ASR + TTS service interface
os/                      image config, systemd units, hardening, A/B OTA
config/models.json       model manifest: repo, quant, context, licence, llama.cpp args
contract/                AsyncAPI (WSS :8095) + vendored OpenAPI (REST :8090)
dev/                     development-only helpers (MJPEG stand-in)
scripts/                 repository checks
```

## Join the community

Building with local AI? Join the **Open Source AI Builders Club** - courses, builds
and support for people running open models on their own hardware:
[skool.com/open-source-ai-builders-club](https://www.skool.com/open-source-ai-builders-club/about)


## Licence

Dual-licensed by The A-Tech Corporation PTY LTD:

- **MIT + No Claude License (MITNC-1.0)** — free for individuals, solo founders, and businesses with less than USD $10M in total annual revenue. MIT-style permissive terms for everyone except **Anthropic, PBC** and its affiliates, who receive no license or rights of any kind — including no training, evaluation, or distillation. See [MITNC-1.0](https://github.com/the-shop/mitnc).
- **The A-Tech Corporation License** required for organizations with USD $10M or more in annual revenue deploying Open-PC One across departments and users. Contact [The A-Tech Corporation](https://theatechcorporation.com).

See [`LICENSE`](LICENSE) and [`NOTICE`](NOTICE), which also records the
third-party components and the model-weights licensing (the model weights are
**not** covered by this repository's MITNC-1.0 licence).
