import os, time, threading, pika, redis

WORKER_ID = os.getenv("WORKER_ID", "1")
FILA = f"fila-{WORKER_ID}"
RABBIT_HOST = os.getenv("RABBIT_HOST", "localhost")
REDIS_HOST = os.getenv("REDIS_HOST", "localhost")

r = redis.Redis(host=REDIS_HOST, port=6379)

def conectar():
    while True:
        try:
            return pika.BlockingConnection(pika.ConnectionParameters(RABBIT_HOST))
        except pika.exceptions.AMQPConnectionError:
            print("aguardando RabbitMQ...")
            time.sleep(2)

def heartbeat():
    while True:
        try:
            r.set(f"worker:{WORKER_ID}", 1, ex=10)
        except redis.RedisError:
            print("redis indisponivel, tentando de novo")
        time.sleep(3)

conexao = conectar()
canal = conexao.channel()
canal.queue_declare(queue=FILA, durable=True)
canal.basic_qos(prefetch_count=1)

# so comeca a dar sinal de vida depois de conectado e com a fila pronta
threading.Thread(target=heartbeat, daemon=True).start()

def processar(ch, method, props, body):
    nota = body.decode()
    print(f"[worker {WORKER_ID}] emitindo {nota}...")
    time.sleep(2)
    print(f"[worker {WORKER_ID}] {nota} emitida")
    ch.basic_ack(delivery_tag=method.delivery_tag)

canal.basic_consume(queue=FILA, on_message_callback=processar)
print(f"[worker {WORKER_ID}] aguardando em {FILA}")
canal.start_consuming()
