"""
Lógica do MQTT Copier: escuta tópicos em um broker e republica em outro.
"""

import threading
import time
from datetime import datetime

import paho.mqtt.client as mqtt

# Estado usado pelos callbacks (preenchido em run())
_config: dict = {}
_source_client: mqtt.Client | None = None
_target_client: mqtt.Client | None = None
_source_connect_done = False
_source_reconnect_lock = threading.Lock()
_source_reconnecting = [False]
_target_reconnect_lock = threading.Lock()
_target_reconnecting = [False]


def _reconnect_after_delay(
    client: mqtt.Client,
    name: str,
    lock: threading.Lock,
    reconnecting_ref: list,
) -> None:
    """Reconecta o cliente após 5 segundos, em thread separada."""
    time.sleep(5)
    try:
        client.reconnect()
        print(f"Reconexão com broker {name} realizada.")
    except Exception as e:
        print(f"Falha ao reconectar em {name}: {e}")
    finally:
        with lock:
            reconnecting_ref[0] = False


def _on_connect_source(
    client: mqtt.Client, userdata, flags, rc, properties=None
) -> None:
    if rc == 0:
        print("Conectado no broker de ORIGEM com sucesso!")
        qos = _config.get("QOS", 1)
        for topic in _config.get("SOURCE_TOPICS", []):
            client.subscribe(topic, qos=qos)
            print(f"  Subscrito em: {topic}")
    else:
        print(f"Falha na conexão com broker origem. Código: {rc}")


def _on_disconnect_source(
    client: mqtt.Client, userdata, disconnect_flags, reason_code, properties=None
) -> None:
    if reason_code != 0:
        with _source_reconnect_lock:
            if _source_reconnecting[0]:
                return
            _source_reconnecting[0] = True
        threading.Thread(
            target=_reconnect_after_delay,
            args=(client, "ORIGEM", _source_reconnect_lock, _source_reconnecting),
            daemon=True,
        ).start()


def _on_connect_target(
    client: mqtt.Client, userdata, flags, rc, properties=None
) -> None:
    global _source_connect_done, _source_client
    if rc == 0:
        print("Conectado no broker de DESTINO com sucesso!")
        if not _source_connect_done and _source_client is not None:
            _source_connect_done = True
            broker = _config.get("SOURCE_BROKER", "localhost")
            port = _config.get("SOURCE_PORT", 1883)
            print(f"Conectando no broker origem: {broker}:{port}")
            _source_client.connect(broker, port, keepalive=60)


def _on_disconnect_target(
    client: mqtt.Client, userdata, disconnect_flags, reason_code, properties=None
) -> None:
    if reason_code != 0:
        with _target_reconnect_lock:
            if _target_reconnecting[0]:
                return
            _target_reconnecting[0] = True
        threading.Thread(
            target=_reconnect_after_delay,
            args=(client, "DESTINO", _target_reconnect_lock, _target_reconnecting),
            daemon=True,
        ).start()


def _on_message_source(
    client: mqtt.Client, userdata, msg: mqtt.MQTTMessage
) -> None:
    try:
        payload_str = msg.payload.decode("utf-8")
    except Exception:
        payload_str = "<binário ou não-UTF8>"

    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    preview = payload_str[:80] + ("..." if len(payload_str) > 80 else "")
    print(f"[{timestamp}] {msg.topic} → {preview}")

    target_topic = msg.topic
    remap = _config.get("REMAP_TOPIC")
    if remap:
        target_topic = remap.format(msg.topic)

    qos = _config.get("QOS", 1)
    if _target_client is None:
        print("   → FALHA: cliente destino não inicializado")
        return
    result = _target_client.publish(
        topic=target_topic,
        payload=msg.payload,
        qos=qos,
        retain=msg.retain,
    )

    if result.rc == mqtt.MQTT_ERR_SUCCESS:
        print(f"   → publicado em {target_topic}")
    else:
        print(f"   → FALHA ao publicar (rc={result.rc})")


def run(config: dict) -> None:
    """Inicia o copier com a configuração fornecida."""
    global _config, _source_client, _target_client, _source_connect_done
    _config.clear()
    _config.update(config)
    _source_connect_done = False
    _source_reconnecting[0] = False
    _target_reconnecting[0] = False

    # Cliente de ORIGEM (escuta)
    _source_client = mqtt.Client(
        protocol=mqtt.MQTTv5,
        callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
    )
    _source_client.on_connect = _on_connect_source
    _source_client.on_disconnect = _on_disconnect_source
    _source_client.on_message = _on_message_source

    if config.get("SOURCE_USERNAME") and config.get("SOURCE_PASSWORD"):
        _source_client.username_pw_set(
            config["SOURCE_USERNAME"],
            config["SOURCE_PASSWORD"],
        )

    # Cliente de DESTINO (publica)
    _target_client = mqtt.Client(
        protocol=mqtt.MQTTv5,
        callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
    )
    _target_client.on_connect = _on_connect_target
    _target_client.on_disconnect = _on_disconnect_target

    if config.get("TARGET_USERNAME") and config.get("TARGET_PASSWORD"):
        _target_client.username_pw_set(
            config["TARGET_USERNAME"],
            config["TARGET_PASSWORD"],
        )

    target_broker = config.get("TARGET_BROKER", "localhost")
    target_port = config.get("TARGET_PORT", 1883)
    print(f"Conectando no broker destino: {target_broker}:{target_port}")
    _target_client.connect(target_broker, target_port, keepalive=60)
    _target_client.loop_start()

    try:
        _source_client.loop_forever()
    except KeyboardInterrupt:
        print("\nEncerrando...")
        _target_client.loop_stop()
        _target_client.disconnect()
        _source_client.disconnect()
        time.sleep(0.5)
        print("Finalizado.")
