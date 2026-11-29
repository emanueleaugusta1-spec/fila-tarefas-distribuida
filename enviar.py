import sys, pika

fila = sys.argv[1] if len(sys.argv) > 1 else "fila-1"
conexao = pika.BlockingConnection(pika.ConnectionParameters("localhost"))
canal = conexao.channel()
canal.queue_declare(queue=fila, durable=True)
for i in range(1, 6):
    canal.basic_publish(exchange="", routing_key=fila, body=f"nota-{i}",
                        properties=pika.BasicProperties(delivery_mode=2))
    print(f"enviada nota-{i} para {fila}")
conexao.close()
