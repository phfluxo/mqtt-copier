# MQTT Copier

Serviço que **escuta** tópicos em um broker MQTT (origem) e **republica** todas as mensagens em outro broker (destino), mantendo payload, QoS e retain. Útil para espelhar dados entre ambientes, backup em outro broker ou encaminhar tráfego para uma fila/analytics.

---

## Como funciona

```
[Broker ORIGEM]  ----(mensagens)---->  [MQTT Copier]  ----(mesmas mensagens)---->  [Broker DESTINO]
     ↑                                      |                                              |
  SOURCE_BROKER                    subscreve SOURCE_TOPICS                    publica nos mesmos
  SOURCE_PORT                      e republish em TARGET_*                     tópicos (ou remapeados)
```

1. O copier conecta primeiro no **broker de destino** e em seguida no **broker de origem**.
2. Inscreve-se nos **tópicos de origem** configurados em `SOURCE_TOPICS` (suporta wildcards, ex.: `slc/#`, `#`).
3. Para cada mensagem recebida na origem, publica no destino no **mesmo tópico** (ou no tópico resultante do **REMAP_TOPIC**, se configurado).
4. Payload, QoS e flag **retain** são preservados.
5. Em caso de queda de conexão (origem ou destino), o copier tenta **reconectar** automaticamente após 5 segundos.

---

## Configuração

As variáveis são lidas do ambiente. Use um arquivo `.env` na raiz do projeto (copie de `.env.example` e ajuste).

| Variável | Obrigatório | Descrição |
|----------|-------------|-----------|
| `SOURCE_BROKER` | Sim | Host do broker de origem (onde o copier escuta). |
| `SOURCE_PORT` | Sim | Porta do broker de origem (ex.: 1883). |
| `SOURCE_USERNAME` | Não | Usuário MQTT na origem. Deixe vazio se não usar auth. |
| `SOURCE_PASSWORD` | Não | Senha MQTT na origem. |
| `SOURCE_TOPICS` | Sim | Tópicos para inscrever, separados por vírgula (ex.: `slc/#`, `sensores/#`). Use `#` para copiar tudo. |
| `TARGET_BROKER` | Sim | Host do broker de destino (para onde as mensagens são enviadas). |
| `TARGET_PORT` | Sim | Porta do broker de destino. |
| `TARGET_USERNAME` | Não | Usuário MQTT no destino. |
| `TARGET_PASSWORD` | Não | Senha MQTT no destino. |
| `REMAP_TOPIC` | Não | Ver seção [Remapeamento de tópico](#remapeamento-de-tópico). Deixe vazio para manter o mesmo tópico. |
| `QOS` | Não | QoS (0, 1 ou 2). Padrão: 1. |

### Rodando em Docker e acessando brokers no host

Se o copier roda em **Docker** e os brokers estão na **máquina host** (portas expostas, ex.: 1883 e 1884), use no `.env`:

- `SOURCE_BROKER=host.docker.internal`
- `TARGET_BROKER=host.docker.internal`

Assim o container consegue alcançar os brokers que estão no host. Se o copier rodar **fora** do Docker (ex.: `poetry run python main.py`), use `localhost` normalmente.

---

## Remapeamento de tópico

Por padrão, cada mensagem é publicada no **mesmo tópico** no destino. Com `REMAP_TOPIC` você define um **prefixo (ou padrão)**:
o valor deve conter exatamente um `{}`, que é substituído pelo tópico original da mensagem.

**Exemplos:**

| `REMAP_TOPIC` (no .env) | Mensagem recebida na origem | Tópico publicado no destino |
|-------------------------|-----------------------------|-----------------------------|
| *(vazio)* | `slc/cmd/ABC123/report` | `slc/cmd/ABC123/report` (igual) |
| `copia/{}` | `slc/cmd/ABC123/report` | `copia/slc/cmd/ABC123/report` |
| `producao/{}` | `slc/cmd/ABC123/report` | `producao/slc/cmd/ABC123/report` |
| `backup/{}` | `sensores/temperatura` | `backup/sensores/temperatura` |
| `site1/{}` | `slc/cmd/XYZ/event` | `site1/slc/cmd/XYZ/event` |

**Quando usar:**

- **Vazio:** destino é espelho da origem (mesmos tópicos). Ideal quando origem e destino têm a mesma estrutura.
- **Com valor:** namespace/prefixo no destino. Útil para separar por ambiente (`producao/...`, `homolog/...`), identificar origem (`copia/slc/...`) ou evitar conflito com tópicos já existentes no mesmo broker (`backup/slc/...`).

---

## Como rodar

### Local (Poetry)

```bash
cp .env.example .env
# Edite .env com os brokers desejados
poetry install
poetry run python main.py
```

### Docker

```bash
cp .env.example .env
# Edite .env (use host.docker.internal se os brokers estiverem no host)
docker compose up -d
```

Logs: `docker compose logs -f mqtt-copier`.

---

## Estrutura do projeto

```
mqtt-copier/
├── main.py           # Entrada: carrega .env e inicia o copier
├── src/
│   ├── config.py     # Leitura da configuração a partir do ambiente
│   └── copier.py     # Lógica MQTT (clientes, callbacks, reconexão)
├── .env.example      # Modelo de variáveis de ambiente
├── Dockerfile
├── docker-compose.yaml
└── pyproject.toml
```

---

## Requisitos

- Python ≥ 3.13 (ou ajuste no `pyproject.toml`)
- Dependências: `paho-mqtt` (≥ 2.1), `python-dotenv` (≥ 1.0)
