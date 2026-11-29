import os, random, sys, time, pika, redis

WORKERS = os.getenv("WORKERS", "1,2,3").split(",")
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

conexao = conectar()
canal = conexao.channel()

def vivos():
    try:
        return [w for w in WORKERS if r.exists(f"worker:{w}")]
    except redis.RedisError:
        return []

def carga(w):
    # carga = quantas mensagens estao esperando na fila do worker
    fila = canal.queue_declare(queue=f"fila-{w}", durable=True)
    return fila.method.message_count

def escolher():
    ativos = vivos()
    if not ativos:
        return None, {}
    if len(ativos) == 1:
        return ativos[0], {ativos[0]: carga(ativos[0])}
    a, b = random.sample(ativos, 2)
    cargas = {a: carga(a), b: carga(b)}
    return (a if cargas[a] <= cargas[b] else b), cargas

total = int(sys.argv[1]) if len(sys.argv) > 1 else 20
enviadas = {w: 0 for w in WORKERS}

for i in range(1, total + 1):
    escolhido, cargas = escolher()
    while escolhido is None:
        print("nenhum worker vivo, aguardando...")
        time.sleep(1)
        escolhido, cargas = escolher()
    canal.basic_publish(exchange="", routing_key=f"fila-{escolhido}",
                        body=f"nota-{i}",
                        properties=pika.BasicProperties(delivery_mode=2))
    enviadas[escolhido] += 1
    print(f"nota-{i} -> worker {escolhido}  (cargas comparadas: {cargas})")
    time.sleep(0.3)

conexao.close()
print("total por worker:", enviadas)
