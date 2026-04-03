# RoboBase

Plataforma para registrar robôs, sua montagem e os dados capturados durante a operação. Nasceu de um projeto LEGO MINDSTORMS com controle Xbox, mas evoluiu para suportar robôs de qualquer tipo.

- Cadastre seu robô e documente a montagem com fotos e componentes
- Capture telemetria em tempo real via BLE (Pybricks) ou HTTP
- Processe e armazene dados em pipeline ETL (Temporal → MongoDB)
- Visualize no dashboard React com ML (survival model) e LLM (Ollama)
- Compartilhe perfis públicos de robôs

## URLs de produção

| URL | Serviço |
|-----|---------|
| [https://robobase.app](https://robobase.app) | Dashboard (React) |
| [https://docs.robobase.app](https://docs.robobase.app) | Documentação (Docusaurus) |
| `https://robobase.app/api` | REST API (dashboard-api) |

## Arquitetura

```
Hub (Pybricks) → BLE → ble-etl-ingest
                            ├→ Redis → telemetry-ws (WebSocket) → dashboard-web
                            └→ Temporal → temporal-worker → MongoDB
                                                               ↑
                                          dashboard-api ←──────┘
                                          survival-model (ML)
                                          ask-frame-llm (LLM via Ollama)
```

## Firmware
Pybricks firmware that runs **directly on the Robobase** (not on the PC). Reads sensors, drives motors, and sends telemetry via `print()` → BLE STDIO characteristic (`c5f50002`) → receptor.

## Licença

Projeto pessoal/educacional. LEGO e Xbox são marcas dos respectivos fabricantes.
